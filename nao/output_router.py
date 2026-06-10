from typing import Callable

from config import OUTPUT_MODE


def deliver_audio_response(audio_file_path: str, local_playback: Callable[[str], None]) -> None:
    if OUTPUT_MODE == "local":
        local_playback(audio_file_path)
        return

    if OUTPUT_MODE == "nao":
        try:
            from nao.audio_player import play_audio
            from nao.file_transfer import send_file_to_nao

            remote_path = send_file_to_nao(audio_file_path)
            play_audio(remote_path)
            return
        except Exception as exc:
            print(f"[WARN] NAO not reachable, falling back to local playback: {exc}")
            local_playback(audio_file_path)
            return

    raise ValueError(f"Unsupported OUTPUT_MODE: {OUTPUT_MODE}")