from config import (
    NAO_IP,
    NAO_PASSWORD,
    NAO_REMOTE_AUDIO_PATH,
    NAO_SSH_PORT,
    NAO_USERNAME,
)


def send_file_to_nao(local_path: str, remote_path: str = NAO_REMOTE_AUDIO_PATH) -> str:
    import paramiko

    transport = paramiko.Transport((NAO_IP, NAO_SSH_PORT))
    transport.connect(username=NAO_USERNAME, password=NAO_PASSWORD)

    sftp = paramiko.SFTPClient.from_transport(transport)
    sftp.put(local_path, remote_path)

    sftp.close()
    transport.close()

    return remote_path