import Accelerate
import CoreMedia
import Foundation

extension MediaImporter {
    /// One Float32 maximum magnitude per 10 ms of the media record. A frame's
    /// bucket follows its PTS (so leading and internal edit gaps are kept)
    /// through an integer frame index: a buffer's PTS is rounded to a frame
    /// once, and each frame is placed by `⌊(startFrame + f) · 100 / rate⌋`,
    /// so where the decoder splits the PCM into buffers cannot move a frame
    /// across a bucket edge, and the same PCM under the same record duration
    /// always writes the same bytes (issue #285). Coverage follows decoded
    /// presentation timestamps, in seconds, independently of that storage
    /// bound, so a shorter record cannot certify an unread track tail.
    ///
    /// `lead` is the MP3 encoder delay Core Audio left in
    /// (`MP3Gapless.leadingTrim`, spec §11 SY-42): every buffer is placed, and
    /// its coverage counted, at its PTS − lead, so the recording's first frame
    /// is bucket 0's and the priming before it falls under the `bucket >= 0`
    /// rule. Zero for every other file, whose buffers are placed at their PTS.
    struct PeakBuckets {
        private var buckets: [Float]
        private var coverage: [(start: Double, end: Double,
                                startUnit: Double, endUnit: Double)] = []
        private(set) var acceptedFrames = 0
        private(set) var failed = false
        private let lead: CMTime

        init(duration: Ticks, lead: CMTime = .zero) {
            self.lead = lead
            let count = max(1, Int((Double(duration) / Double(ReelTime.perSecond)
                * Double(MediaImporter.peakBucketsPerSecond)).rounded(.up)))
            buckets = [Float](repeating: 0, count: count)
        }

        var data: Data { buckets.withUnsafeBufferPointer { Data(buffer: $0) } }

        /// A malformed nonempty buffer latches failure. No bytes from it
        /// contribute either waveform values or claimed coverage.
        mutating func add(_ sample: CMSampleBuffer) -> Bool {
            guard !failed else { return false }
            let frames = CMSampleBufferGetNumSamples(sample)
            guard frames >= 0 else { failed = true; return false }
            if frames == 0 { return true }
            guard CMSampleBufferIsValid(sample), CMSampleBufferDataIsReady(sample),
                let format = CMSampleBufferGetFormatDescription(sample),
                let asbd = CMAudioFormatDescriptionGetStreamBasicDescription(format)?.pointee,
                asbd.mFormatID == kAudioFormatLinearPCM,
                asbd.mSampleRate.isFinite, asbd.mSampleRate > 0,
                asbd.mBitsPerChannel == 32, asbd.mFramesPerPacket == 1,
                asbd.mChannelsPerFrame > 0,
                asbd.mFormatFlags & kAudioFormatFlagIsFloat != 0,
                asbd.mFormatFlags & kAudioFormatFlagIsPacked != 0,
                asbd.mFormatFlags & kAudioFormatFlagIsBigEndian == 0,
                asbd.mFormatFlags & kAudioFormatFlagIsNonInterleaved == 0,
                let block = CMSampleBufferGetDataBuffer(sample)
            else { failed = true; return false }
            let channels = Int(asbd.mChannelsPerFrame)
            let (samplesCount, samplesOverflow) = frames.multipliedReportingOverflow(by: channels)
            let (expectedBytes, bytesOverflow) = samplesCount.multipliedReportingOverflow(by: 4)
            guard !samplesOverflow, !bytesOverflow,
                asbd.mBytesPerFrame == channels * 4,
                asbd.mBytesPerPacket == asbd.mBytesPerFrame,
                CMBlockBufferGetDataLength(block) == expectedBytes,
                CMSampleBufferGetTotalSampleSize(sample) == expectedBytes,
                expectedBytes > 0
            else { failed = true; return false }
            let stamp = CMSampleBufferGetPresentationTimeStamp(sample)
            let time = lead == .zero ? stamp : CMTimeSubtract(stamp, lead)
            guard time.isNumeric, time.timescale > 0 else { failed = true; return false }
            let start = CMTimeGetSeconds(time)
            let end = start + Double(frames) / asbd.mSampleRate
            guard start.isFinite, end.isFinite, end > start else {
                failed = true; return false
            }
            var samples = [Float](repeating: 0, count: samplesCount)
            let copied = samples.withUnsafeMutableBytes { raw -> OSStatus in
                guard let base = raw.baseAddress else { return -1 }
                return CMBlockBufferCopyDataBytes(
                    block, atOffset: 0, dataLength: expectedBytes, destination: base)
            }
            guard copied == noErr, samples.allSatisfy({ $0.isFinite }) else {
                failed = true; return false
            }

            // Timestamp placement preserves genuine leading and internal edit
            // gaps. The PTS is rounded to a frame index once; every frame's
            // bucket follows from that integer index, never from float
            // seconds, so a buffer edge at k/100 s cannot floor to k − 1.
            // Group adjacent frames in each bucket for a vDSP maximum;
            // values above full scale are deliberately retained.
            let startFrame = (start * asbd.mSampleRate).rounded()
            guard startFrame.isFinite, abs(startFrame) < 9_007_199_254_740_992 else {
                failed = true; return false
            }
            func bucketOf(_ frame: Int) -> Double {
                floor((startFrame + Double(frame))
                      * Double(MediaImporter.peakBucketsPerSecond) / asbd.mSampleRate)
            }
            var frame = 0
            while frame < frames {
                let bucketDouble = bucketOf(frame)
                guard bucketDouble.isFinite, bucketDouble >= Double(Int.min),
                    bucketDouble < Double(Int.max) else { failed = true; return false }
                let bucket = Int(bucketDouble)
                var take = 1
                while frame + take < frames {
                    if bucketOf(frame + take) != bucketDouble { break }
                    take += 1
                }
                if bucket >= 0 && bucket < buckets.count {
                    var magnitude: Float = 0
                    samples.withUnsafeBufferPointer { buffer in
                        if let base = buffer.baseAddress {
                            vDSP_maxmgv(base + frame * channels, 1, &magnitude,
                                        vDSP_Length(take * channels))
                        }
                    }
                    buckets[bucket] = max(buckets[bucket], magnitude)
                }
                frame += take
            }
            acceptedFrames += frames
            // An exact integer timestamp such as 0/1 has no whole-second
            // uncertainty. Keep the decoded edge's own precision; an
            // unrelated buffer must not enlarge its allowance.
            let timestampUnit = time.value % Int64(time.timescale) == 0
                ? 0 : 1 / Double(time.timescale)
            let edgeUnit = max(1 / asbd.mSampleRate, timestampUnit)
            insertCoverage(start: start, end: end, unit: edgeUnit)
            return true
        }

        private mutating func insertCoverage(start: Double, end: Double, unit: Double) {
            var next = (start: start, end: end, startUnit: unit, endUnit: unit)
            var result: [(start: Double, end: Double,
                          startUnit: Double, endUnit: Double)] = []
            var inserted = false
            for old in coverage {
                if old.end < next.start - 1e-9 {
                    result.append(old)
                } else if next.end < old.start - 1e-9 {
                    if !inserted { result.append(next); inserted = true }
                    result.append(old)
                } else {
                    if old.start < next.start {
                        next.start = old.start
                        next.startUnit = old.startUnit
                    }
                    if old.end > next.end {
                        next.end = old.end
                        next.endUnit = old.endUnit
                    }
                }
            }
            if !inserted { result.append(next) }
            coverage = result
        }

        /// At each outer boundary permit at most its decoded PCM frame or
        /// fractional CMTime unit. Exact coverage needs no allowance. No
        /// allowance bridges an internal gap or reaches a whole bucket.
        ///
        /// `packet` is one packet of the track in seconds. The END of the last
        /// range alone may also fall short by less than two of them: Core
        /// Audio's AAC decoder holds back 2,112 frames and a file may declare
        /// only 1,024, so a whole file's reader completes up to 1,088 frames
        /// early (spec §11 #736). Only a COMPLETED reader's caller passes it.
        func covers(_ expectedRanges: [CMTimeRange], packet: Double = 0) -> Bool {
            guard !failed, acceptedFrames > 0, !expectedRanges.isEmpty else { return false }
            for (index, range) in expectedRanges.enumerated() {
                let tail = index == expectedRanges.count - 1 ? 2 * packet : 0
                guard range.isValid, range.start.isNumeric, range.duration.isNumeric,
                    CMTimeCompare(range.duration, .zero) > 0 else { return false }
                let start = CMTimeGetSeconds(range.start)
                let end = CMTimeGetSeconds(CMTimeRangeGetEnd(range))
                guard start.isFinite, end.isFinite, end > start else { return false }
                // A fractional target such as AAC's 1250/1000 can differ
                // from decoded frames by one millisecond. Exact boundaries
                // and exact full coverage do not need metadata tolerance.
                func roundingUnit(_ time: CMTime) -> Double {
                    time.value % Int64(time.timescale) == 0
                        ? 0 : 1 / Double(time.timescale)
                }
                guard coverage.contains(where: {
                    let startShortfall = max(0, $0.start - start)
                    let endShortfall = max(0, end - $0.end)
                    if startShortfall == 0 && endShortfall == 0 { return true }
                    let bucket = 1 / Double(MediaImporter.peakBucketsPerSecond)
                    let startUnit = max($0.startUnit, roundingUnit(range.start))
                    let endUnit = max($0.endUnit,
                                      roundingUnit(CMTimeRangeGetEnd(range)))
                    return (startShortfall == 0 ||
                            startUnit < bucket && startShortfall <= startUnit)
                        && (endShortfall == 0 || endShortfall < tail ||
                            endUnit < bucket && endShortfall <= endUnit)
                }) else { return false }
            }
            return true
        }
    }
}
