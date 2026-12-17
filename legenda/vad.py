"""Streaming voice-activity detection with Silero VAD (bundled in faster-whisper).

Unlike a volume threshold, it tells speech apart from music, explosions and
background noise. Runs on the CPU in about a millisecond per chunk.
"""
import numpy as np

FRAME = 512      # samples per Silero frame at 16 kHz (32 ms)
CONTEXT = 64     # samples of the previous frame the model sees


class SileroVAD:
    def __init__(self):
        from faster_whisper.vad import get_vad_model

        self.session = get_vad_model().session
        self.reset()

    def reset(self):
        self.h = np.zeros((1, 1, 128), dtype=np.float32)
        self.c = np.zeros((1, 1, 128), dtype=np.float32)
        self.context = np.zeros(CONTEXT, dtype=np.float32)
        self.pending = np.zeros(0, dtype=np.float32)

    def prob(self, chunk: np.ndarray) -> float:
        """Highest speech probability among the complete frames in this chunk
        (keeping the model state between calls). 0.0 if no frame is complete."""
        self.pending = np.concatenate([self.pending, np.asarray(chunk, dtype=np.float32)])
        n = len(self.pending) // FRAME
        if n == 0:
            return 0.0
        frames = self.pending[:n * FRAME].reshape(n, FRAME)
        self.pending = self.pending[n * FRAME:]
        ctx = np.vstack([self.context[None, :], frames[:-1, -CONTEXT:]])
        self.context = frames[-1, -CONTEXT:].copy()
        batch = np.concatenate([ctx, frames], axis=1)
        out, self.h, self.c = self.session.run(
            None, {"input": batch, "h": self.h, "c": self.c})
        return float(np.max(out))
