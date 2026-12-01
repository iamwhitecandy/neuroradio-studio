import asyncio
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List
import edge_tts
import numpy as np
from gtts import gTTS

from config import FFMPEG_EXE, JINGLES_DIR, SEGMENTS_DIR, VOICES
from core.phonetics import normalize_for_russian_tts


class AudioMixer:
    def __init__(self):
        self.jingle_path = JINGLES_DIR / "orb_chime.wav"
        self.bed_path = JINGLES_DIR / "orb_bed.wav"
        self.chapter_pause_path = JINGLES_DIR / "pause_chapter_1650ms.wav"
        self.topic_divider_path = JINGLES_DIR / "topic_divider_2500ms.wav"
        self.ensure_sound_assets()

    def ensure_sound_assets(self) -> None:
        if not self.jingle_path.exists():
            self._create_orb_chime(self.jingle_path)
        if not self.bed_path.exists():
            self._create_orb_bed(self.bed_path)
        if not self.chapter_pause_path.exists():
            self._create_silence(self.chapter_pause_path, duration=1.65)
        if not self.topic_divider_path.exists():
            self._create_topic_divider(self.topic_divider_path)

    def _create_silence(self, path: Path, duration: float = 1.65) -> None:
        sr = 44100
        samples = np.zeros((int(sr * duration), 2), dtype=np.int16)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(samples.tobytes())

    def _create_topic_divider(self, path: Path) -> None:
        sr = 44100
        dur = 2.50
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)
        left = np.zeros_like(t)
        right = np.zeros_like(t)

        tones = [
            (329.63, 0.60, 0.14),  # E4
            (440.00, 0.88, 0.15),  # A4
            (659.25, 1.12, 0.10),  # E5
        ]
        for idx, (freq, start_t, amp) in enumerate(tones):
            mask = t >= start_t
            rel_t = np.maximum(0, t - start_t)
            env = np.exp(-3.2 * rel_t) * (1 - np.exp(-35 * rel_t))
            sig_l = amp * np.sin(2 * np.pi * freq * rel_t) * env * mask
            sig_r = amp * np.sin(2 * np.pi * (freq * 1.003) * rel_t) * env * mask
            left += sig_l * (1.05 if idx % 2 == 0 else 0.85)
            right += sig_r * (0.85 if idx % 2 == 0 else 1.05)

        stereo = np.vstack((left, right)).T
        stereo = np.clip(stereo * 0.55, -1.0, 1.0)
        pcm = (stereo * 32767).astype(np.int16)

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    def _create_orb_chime(self, path: Path) -> None:
        sr = 44100
        dur = 1.15
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)

        notes = [
            (523.25, 0.0, 0.20),
            (659.25, 0.09, 0.18),
            (783.99, 0.18, 0.18),
            (987.77, 0.27, 0.22),
        ]
        left = np.zeros_like(t)
        right = np.zeros_like(t)

        for idx, (freq, start_t, amp) in enumerate(notes):
            mask = t >= start_t
            rel_t = np.maximum(0, t - start_t)
            env = np.exp(-3.4 * rel_t) * (1 - np.exp(-60 * rel_t))
            sig_l = amp * np.sin(2 * np.pi * freq * rel_t) * env * mask
            sig_r = amp * np.sin(2 * np.pi * (freq * 1.002) * rel_t) * env * mask
            left += sig_l * (1.05 if idx % 2 == 0 else 0.85)
            right += sig_r * (0.85 if idx % 2 == 0 else 1.05)

        stereo = np.vstack((left, right)).T
        stereo = np.clip(stereo * 0.6, -1.0, 1.0)
        pcm = (stereo * 32767).astype(np.int16)

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    def _create_orb_bed(self, path: Path) -> None:
        sr = 44100
        dur = 140.0
        t = np.linspace(0, dur, int(sr * dur), endpoint=False)

        pad1 = 0.22 * np.sin(2 * np.pi * 110.0 * t) + 0.14 * np.sin(2 * np.pi * 164.81 * t)
        pad2 = 0.16 * np.sin(2 * np.pi * 220.0 * t + 0.3 * np.sin(2 * np.pi * 0.2 * t))
        pulse = 0.14 * np.sin(2 * np.pi * 55.0 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 1.5 * t))

        left = pad1 + pad2 * 0.9 + pulse
        right = pad1 * 0.95 + pad2 * 1.08 + pulse

        stereo = np.vstack((left, right)).T
        stereo = np.clip(stereo * 0.45, -1.0, 1.0)
        pcm = (stereo * 32767).astype(np.int16)

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    async def _synthesize_one_async(self, text: str, speaker_key: str, out_path: Path) -> bool:
        # Buffer full stream in memory before writing to avoid partial truncated MP3s on timeout
        voice_cfg = VOICES.get(speaker_key, VOICES["aura"])
        clean_text = normalize_for_russian_tts(text)
        if not clean_text:
            clean_text = "Информационный контур активен."

        for _ in range(2):
            try:
                comm = edge_tts.Communicate(
                    text=clean_text,
                    voice=voice_cfg["id"],
                    rate=voice_cfg["rate"],
                    pitch=voice_cfg["pitch"],
                    connect_timeout=8,
                    receive_timeout=25,
                )
                buf = bytearray()

                async def _collect():
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            buf.extend(chunk["data"])

                await asyncio.wait_for(_collect(), timeout=55.0)
                if len(buf) > 1500:
                    with open(out_path, "wb") as f:
                        f.write(buf)
                    return True
            except Exception:
                await asyncio.sleep(0.6)

        try:
            tts = gTTS(text=clean_text, lang="ru")
            tts.save(str(out_path))
            return out_path.exists() and out_path.stat().st_size > 500
        except Exception:
            return False

    async def _synthesize_all_lines_parallel(
        self, lines: List[Dict[str, str]], segment_id: str
    ) -> List[tuple[int, str, Path]]:
        sem = asyncio.Semaphore(3)

        async def _sem_synth(text_in: str, spk: str, out_p: Path) -> bool:
            async with sem:
                return await self._synthesize_one_async(text_in, spk, out_p)

        tasks = []
        meta = []
        for idx, line in enumerate(lines):
            speaker_key = line.get("speaker", "aura")
            if speaker_key not in VOICES:
                speaker_key = "aura"
            tts_input = line.get("tts_text") or line.get("text", "")
            part_mp3 = SEGMENTS_DIR / f"tmp_{segment_id}_{idx}.mp3"
            tasks.append(_sem_synth(tts_input, speaker_key, part_mp3))
            meta.append((idx, speaker_key, part_mp3))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        completed = []
        for (idx, speaker_key, part_mp3), ok in zip(meta, results):
            if ok is True and part_mp3.exists():
                completed.append((idx, speaker_key, part_mp3))
        return completed

    def render_dj_segment(self, lines: List[Dict[str, str]], segment_id: str) -> Dict[str, Any]:
        temp_files: List[Path] = []
        final_mp3 = SEGMENTS_DIR / f"seg_{segment_id}.mp3"
        voice_concat_wav = SEGMENTS_DIR / f"tmp_voice_{segment_id}.wav"

        try:
            synth_parts = asyncio.run(self._synthesize_all_lines_parallel(lines, segment_id))

            for idx, speaker_key, part_mp3 in synth_parts:
                voice_cfg = VOICES[speaker_key]
                dsp_mode = voice_cfg.get("dsp_mode", "aura_crystal")
                part_wav = SEGMENTS_DIR / f"tmp_{segment_id}_{idx}.wav"

                if dsp_mode == "orion_deep":
                    af_filter = (
                        "asetrate=24000*0.88,aresample=44100,atempo=1.09,"
                        "highpass=f=85,aecho=0.92:0.90:14:0.12,"
                        "dynaudnorm=f=150:g=11:p=0.92:m=4.0"
                    )
                else:
                    af_filter = (
                        "highpass=f=95,treble=g=2.5,aecho=0.92:0.90:10:0.10,"
                        "dynaudnorm=f=150:g=11:p=0.92:m=4.0"
                    )

                subprocess.run(
                    [
                        FFMPEG_EXE,
                        "-y",
                        "-i",
                        str(part_mp3),
                        "-af",
                        af_filter,
                        "-ar",
                        "44100",
                        "-ac",
                        "2",
                        str(part_wav),
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if part_wav.exists():
                    temp_files.append(part_wav)
                if part_mp3.exists():
                    part_mp3.unlink()

            if not temp_files:
                subprocess.run(
                    [FFMPEG_EXE, "-y", "-i", str(self.jingle_path), "-b:a", "192k", str(final_mp3)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return {"filename": final_mp3.name, "duration": 1.2}

            concat_list_file = SEGMENTS_DIR / f"concat_{segment_id}.txt"
            seq_paths: List[Path] = [self.jingle_path]
            for i, wav_p in enumerate(temp_files):
                seq_paths.append(wav_p)
                if i < len(temp_files) - 1:
                    pause_type = lines[i].get("pause_after", "topic") if i < len(lines) else "topic"
                    if pause_type == "chapter":
                        seq_paths.append(self.chapter_pause_path)
                    else:
                        seq_paths.append(self.topic_divider_path)

            with open(concat_list_file, "w", encoding="utf-8") as f:
                for p in seq_paths:
                    safe_p = str(p.resolve()).replace("\\", "/")
                    f.write(f"file '{safe_p}'\n")

            subprocess.run(
                [
                    FFMPEG_EXE,
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(concat_list_file),
                    "-c",
                    "copy",
                    str(voice_concat_wav),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if concat_list_file.exists():
                concat_list_file.unlink()

            voice_duration = 5.0
            if voice_concat_wav.exists():
                with wave.open(str(voice_concat_wav), "rb") as wf:
                    voice_duration = wf.getnframes() / float(wf.getframerate())

            fade_out_start = max(0.5, voice_duration - 1.2)
            # normalize=0 prevents amix from halving voice gain (-6 dB)
            filter_complex = (
                f"[0:a]volume=1.85[voice];"
                f"[1:a]atrim=0:{voice_duration + 0.4:.2f},volume=0.07,"
                f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=1.2[bed];"
                f"[voice][bed]amix=inputs=2:duration=first:normalize=0,"
                f"alimiter=level_in=1.0:level_out=0.96:limit=0.96[out]"
            )

            subprocess.run(
                [
                    FFMPEG_EXE,
                    "-y",
                    "-i",
                    str(voice_concat_wav),
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(self.bed_path),
                    "-filter_complex",
                    filter_complex,
                    "-map",
                    "[out]",
                    "-b:a",
                    "192k",
                    str(final_mp3),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            return {
                "filename": final_mp3.name,
                "duration": round(voice_duration, 1),
            }
        finally:
            for tf in temp_files:
                if tf.exists():
                    try:
                        tf.unlink()
                    except Exception:
                        pass
            if voice_concat_wav.exists():
                try:
                    voice_concat_wav.unlink()
                except Exception:
                    pass

    def cleanup_old_segments(self, keep_filenames: set[str]) -> None:
        for p in SEGMENTS_DIR.glob("seg_*.mp3"):
            if p.name not in keep_filenames:
                try:
                    p.unlink()
                except Exception:
                    pass
