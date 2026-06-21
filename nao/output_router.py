from typing import Callable

from config import OUTPUT_MODE


def _play_in_background(remote_path: str) -> None:
    """Pornește redarea pe robot într-un fir separat, fără a bloca apelantul."""

    import threading

    from nao.audio_player import play_audio

    def _safe_play() -> None:
        try:
            play_audio(remote_path)
        except Exception as exc:  # pragma: no cover - doar logare
            print(f"[WARN] Redare asincronă eșuată: {exc}")

    thread = threading.Thread(target=_safe_play, daemon=True)
    thread.start()


def deliver_audio_response(
    audio_file_path: str,
    local_playback: Callable[[str], None],
    wait_for_playback: bool = True,
) -> None:
    """Livrează răspunsul audio în funcție de modul de ieșire.

    Dacă ``wait_for_playback`` este ``False``, transferul se face sincron (e
    necesar pentru ca fișierul să existe pe robot), dar redarea propriu-zisă
    rulează asincron, astfel încât apelantul nu mai așteaptă durata audio.
    """

    if OUTPUT_MODE == "local":
        local_playback(audio_file_path)
        return

    if OUTPUT_MODE == "nao":
        from nao.audio_player import play_audio
        from nao.file_transfer import send_file_to_nao

        remote_path = send_file_to_nao(audio_file_path)
        if wait_for_playback:
            play_audio(remote_path)
        else:
            _play_in_background(remote_path)
        return

    raise ValueError(f"Unsupported OUTPUT_MODE: {OUTPUT_MODE}")