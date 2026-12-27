import AVFoundation
import Foundation

// The CF object around `AudioTapContext`: a pure move out of `AudioTap.swift`, whose head says
// how the tap works, at the 600-line cap (#834).

/// Builds the `MTAudioProcessingTap` for one composition audio track.
enum AudioTap {
    /// nil when the track needs no processing AND is not being metered, or
    /// when MediaToolbox refuses to make a tap — in which case the track plays
    /// and exports unprocessed and unmetered, which is the old behaviour
    /// rather than a failed build.
    ///
    /// A `meter` alone is enough to earn a tap: a metering build wants a level
    /// from every audio track, including the ones no clip has asked anything
    /// of. That tap builds no chain and touches no sample — it fetches its
    /// source audio, hands it straight on, and measures it.
    ///
    /// An `isolation` with spans earns one too (spec §11 AU-53); an empty one
    /// — every render still pending — does not, so the clip plays dry
    /// through exactly the path it had.
    static func make(
        for track: AudioTrackDSP?, isolation: AudioIsolationTrack?, meter: LevelMeterSink?,
        retimed: [AudioRetimedSpan] = []
    ) -> MTAudioProcessingTap? {
        let track = track ?? .inert
        guard track.isActive || !(isolation?.isEmpty ?? true) || meter != nil else { return nil }
        // Retained here, released in `finalize` (or below, if no tap is made):
        // the tap owns the context and outlives every Swift reference to it.
        let context = Unmanaged.passRetained(
            AudioTapContext(
                track: track, isolation: isolation, meter: meter, retimed: retimed)).toOpaque()
        var callbacks = MTAudioProcessingTapCallbacks(
            version: kMTAudioProcessingTapCallbacksVersion_0,
            clientInfo: context,
            init: { _, clientInfo, storageOut in storageOut.pointee = clientInfo },
            finalize: { tap in
                Unmanaged<AudioTapContext>
                    .fromOpaque(MTAudioProcessingTapGetStorage(tap)).release()
            },
            prepare: { tap, maxFrames, format in
                let context = Unmanaged<AudioTapContext>
                    .fromOpaque(MTAudioProcessingTapGetStorage(tap)).takeUnretainedValue()
                context.prepare(
                    channelCount: Int(format.pointee.mChannelsPerFrame),
                    sampleRate: format.pointee.mSampleRate, maxFrames: Int(maxFrames),
                    formatFlags: format.pointee.mFormatFlags,
                    bitsPerChannel: format.pointee.mBitsPerChannel)
            },
            unprepare: { tap in
                Unmanaged<AudioTapContext>
                    .fromOpaque(MTAudioProcessingTapGetStorage(tap))
                    .takeUnretainedValue().unprepare()
            },
            process: { tap, numberFrames, _, bufferListInOut, numberFramesOut, flagsOut in
                let context = Unmanaged<AudioTapContext>
                    .fromOpaque(MTAudioProcessingTapGetStorage(tap)).takeUnretainedValue()
                var timeRange = CMTimeRange()
                // The source audio must be fetched even when nothing will be
                // done to it: this call is what hands the buffer on.
                guard MTAudioProcessingTapGetSourceAudio(
                    tap, numberFrames, bufferListInOut, flagsOut, &timeRange,
                    numberFramesOut) == noErr
                else {
                    numberFramesOut.pointee = 0
                    return
                }
                // `MTAudioProcessingTapFlags` is a plain bit field, not an
                // `OptionSet`: the header declares it `uint32_t`.
                let startOfStream =
                    flagsOut.pointee & MTAudioProcessingTapFlags(
                        kMTAudioProcessingTapFlag_StartOfStream) != 0
                // Source audio has a duration; the player's filler has none
                // (zero while paused or at a seek, not numeric before the
                // first buffer), measured for AU-161.
                context.process(
                    bufferListInOut, frames: Int(numberFramesOut.pointee),
                    time: timeRange.start, startOfStream: startOfStream,
                    sourced: timeRange.duration.isNumeric && timeRange.duration.value > 0)
            })

        var tap: MTAudioProcessingTap?
        guard MTAudioProcessingTapCreate(
            kCFAllocatorDefault, &callbacks, kMTAudioProcessingTapCreationFlag_PreEffects,
            &tap) == noErr
        else {
            // The context was retained for a tap that does not exist.
            Unmanaged<AudioTapContext>.fromOpaque(context).release()
            return nil
        }
        return tap
    }
}
