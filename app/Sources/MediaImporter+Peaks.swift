import AVFoundation
import CoreMedia
import Foundation

/// The await-free reader and publisher for the peaks pass. Asset properties
/// are loaded by `MediaImporter.peaks`, which owns the async boundary.
extension MediaImporter {
    /// 2 since spec §11 SY-42: an MP3 whose encoder delay Core Audio leaves in
    /// is read past it, so every peaks file made before is made again once.
    static let peaksVersion = 2

    struct PeaksStamp: Codable, Equatable {
        let source: CacheStamp
        let version: Int

        init(_ source: CacheStamp) {
            self.source = source
            self.version = MediaImporter.peaksVersion
        }
    }

    static func readPeaksStamp(at url: URL) -> PeaksStamp? {
        guard let data = try? Data(contentsOf: url),
            let marker = try? JSONDecoder().decode(PeaksStamp.self, from: data),
            marker.version == peaksVersion
        else { return nil }
        return marker
    }

    static func peaksAreCurrent(for media: MediaSnapshot, stamp: CacheStamp?, in cacheDir: URL)
        -> Bool
    {
        guard let stamp,
            readPeaksStamp(at: peaksMarkerURL(for: media.id, in: cacheDir)) == PeaksStamp(stamp)
        else { return false }
        return loadPeaks(for: media.id, in: cacheDir) != nil
    }

    /// Intersect the selected track's target edits with its numeric extent.
    /// An explicitly empty edit is a gap. No segments means the ordinary
    /// unedited track, whose whole timeRange is required.
    static func expectedPeaksRanges(
        trackRange: CMTimeRange, segments: [AVAssetTrackSegment]
    ) -> [CMTimeRange]? {
        guard trackRange.isValid, trackRange.duration.isNumeric,
            CMTimeCompare(trackRange.duration, .zero) > 0 else { return nil }
        let targets = segments.isEmpty ? [trackRange] : segments.filter { !$0.isEmpty }
            .map { $0.timeMapping.target }
        var intervals: [CMTimeRange] = []
        for target in targets {
            guard target.isValid, target.duration.isNumeric else { return nil }
            let clipped = CMTimeRangeGetIntersection(trackRange, otherRange: target)
            if clipped.isValid, clipped.duration.isNumeric,
                CMTimeCompare(clipped.duration, .zero) > 0 { intervals.append(clipped) }
        }
        intervals.sort { CMTimeCompare($0.start, $1.start) < 0 }
        var merged: [CMTimeRange] = []
        for interval in intervals {
            if let last = merged.last,
                CMTimeCompare(interval.start, CMTimeRangeGetEnd(last)) <= 0 {
                merged[merged.count - 1] = CMTimeRangeFromTimeToTime(
                    start: last.start, end: CMTimeMaximum(CMTimeRangeGetEnd(last),
                                                          CMTimeRangeGetEnd(interval)))
            } else { merged.append(interval) }
        }
        return merged
    }

    /// One packet of a track in these formats, in seconds, the longest when
    /// they differ: PCM's is a frame, and a format that states no fixed count
    /// (Opus) gives 0, so `covers` allows it nothing more (spec §11 #736).
    static func packetSeconds(_ formats: [CMFormatDescription]) -> Double {
        formats.compactMap { format -> Double? in
            guard let asbd = CMAudioFormatDescriptionGetStreamBasicDescription(format)?.pointee,
                asbd.mSampleRate.isFinite, asbd.mSampleRate > 0 else { return nil }
            return Double(asbd.mFramesPerPacket) / asbd.mSampleRate
        }.max() ?? 0
    }

    /// Answers false for an attempt that could not read a file it found,
    /// which `CacheLedger.giveUp` asks after (spec §11 #736); a file with no
    /// stamp was not there to read.
    static func misread(_ pass: CachePass?, stamp: CacheStamp?) -> Bool {
        if let pass, stamp != nil { CacheLedger.shared.attempt(pass, misread: true) }
        return false
    }

    /// Each range shifted by −lead and intersected with [0, +∞); empty ones
    /// dropped. `expectedPeaksRanges` stays in the track's own timeline; this
    /// is where the peaks of a delayed MP3 (`PeakBuckets`' `lead`) must reach.
    static func peaksRanges(_ ranges: [CMTimeRange], less lead: CMTime) -> [CMTimeRange] {
        guard lead != .zero else { return ranges }
        let after = CMTimeRange(start: .zero, duration: .positiveInfinity)
        return ranges.compactMap { range in
            let shifted = CMTimeRangeGetIntersection(
                CMTimeRange(start: CMTimeSubtract(range.start, lead), duration: range.duration),
                otherRange: after)
            guard shifted.isValid, !shifted.isEmpty else { return nil }
            return shifted
        }
    }

    @discardableResult
    static func writePeaks(
        for media: MediaSnapshot, asset: AVURLAsset, track: AVAssetTrack,
        expectedRanges: [CMTimeRange], packet: Double = 0, stamp: CacheStamp?,
        into cacheDir: URL, pass: CachePass? = nil
    ) -> Bool {
        guard let reader = try? AVAssetReader(asset: asset) else {
            return misread(pass, stamp: stamp)
        }
        // The MP3 encoder delay Core Audio left in (spec §11 SY-42): decoded
        // from 0 and placed at PTS − lead, so the priming falls before bucket 0.
        let lead = MP3Gapless.leadingTrim(of: asset.url, track: track)
        let output = AVAssetReaderTrackOutput(
            track: track,
            outputSettings: [
                AVFormatIDKey: kAudioFormatLinearPCM,
                AVLinearPCMBitDepthKey: 32,
                AVLinearPCMIsFloatKey: true,
                AVLinearPCMIsBigEndianKey: false,
                AVLinearPCMIsNonInterleaved: false,
            ])
        output.alwaysCopiesSampleData = false
        guard reader.canAdd(output) else { return misread(pass, stamp: stamp) }
        reader.add(output)
        guard reader.startReading() else { return misread(pass, stamp: stamp) }

        var peaks = PeakBuckets(duration: media.duration, lead: lead)
        while let sample = output.copyNextSampleBuffer() {
            if !peaks.add(sample) { break }
        }
        // A nil next buffer can mean either completion or decoder failure.
        // Cancelling first would erase that distinction.
        let status = reader.status
        reader.cancelReading()
        return finishPeaks(peaks, status: status,
                           expectedRanges: peaksRanges(expectedRanges, less: lead),
                           packet: packet, for: media, stamp: stamp, into: cacheDir, pass: pass)
    }

    /// The only publication path, shared by the actual reader and the probe.
    /// The directory, the `.bin`, its marker (or the `.bin`'s removal) and
    /// the post run inside one `CacheLedger.publish` — the directory too,
    /// because a save's swap can take the one made before the wait; answers
    /// whether it published.
    @discardableResult
    static func finishPeaks(
        _ peaks: PeakBuckets, status: AVAssetReader.Status,
        expectedRanges: [CMTimeRange], packet: Double = 0, for media: MediaSnapshot,
        stamp: CacheStamp?, into cacheDir: URL, pass: CachePass? = nil
    ) -> Bool {
        guard status == .completed, !peaks.failed, peaks.acceptedFrames > 0,
            peaks.covers(expectedRanges, packet: packet), let stamp
        else { return misread(pass, stamp: stamp) }
        let file = peaksURL(for: media.id, in: cacheDir)
        let marker = peaksMarkerURL(for: media.id, in: cacheDir)
        var published = false
        CacheLedger.shared.publish(in: cacheDir, for: pass, as: "peaks") {
            guard ensureDirectory(file.deletingLastPathComponent()) else { return }
            guard (try? peaks.data.write(to: file, options: .atomic)) != nil else { return }
            guard writeStamp(PeaksStamp(stamp), to: marker) else {
                try? FileManager.default.removeItem(at: file)
                return
            }
            postCacheChange(media: media.id, kind: peaksKind)
            published = true
        }
        return published
    }
}
