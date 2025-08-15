import os
import time
from datetime import datetime
import pandas as pd
import yt_dlp

# =====================
# CONFIG
# =====================
CUTOFF_HOUR = 23
CUTOFF_MINUTE = 50
SLEEP_INTERVAL = 600  # 10 minutes between checks
DONE_FILE = "example.txt"

# =====================
# FUNCTIONS
# =====================
def Gett(video_url):
    """Get the smallest filesize 360p/480p video + smallest audio."""
    try:
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'noplaylist': True,
            'skip_download': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)
            formats_df = pd.DataFrame(info.get('formats', []))

            # Filter video formats
            video_df = formats_df[
                formats_df['resolution'].astype(str).str.contains('360|480', na=False)
            ].sort_values(by='filesize', na_position='last')

            # Filter audio formats
            audio_df = formats_df[
                (formats_df['vcodec'] == 'none') & (formats_df['acodec'] != 'none')
            ].sort_values(by='filesize', na_position='last')

            if not video_df.empty and not audio_df.empty:
                vid_id = video_df.iloc[0]['format_id']
                aud_id = audio_df.iloc[0]['format_id']
                return f"{vid_id}+{aud_id}"

    except Exception as e:
        print(f"[Gett ERROR] {e}")

    return None


def Download(path, link, form):
    """Download video with given format or fallback to <=480p."""
    ydl_opts = {
        'format': form if form else 'bestvideo[height<=480]+bestaudio/best[height<=480]',
        'outtmpl': f'{path}/%(title)s-%(duration)s.%(ext)s',
        'merge_output_format': 'mp4',
        'quiet': False,
        'no_warnings': True,
        'noplaylist': True,
        'postprocessors': [{
            'key': 'FFmpegVideoConvertor',
            'preferedformat': 'mp4',
        }]
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([link])


def load_done_indexes():
    """Load already processed indexes from DONE_FILE."""
    if os.path.isfile(DONE_FILE):
        try:
            with open(DONE_FILE, "r", encoding="utf-8") as f:
                content = f.read()
                K = content.split("#")
        except Exception as e:
            print(e)
    else:
        K = []
    return K


def save_done_indexes(done_indexes):
    if os.path.isfile(DONE_FILE):
        with open(DONE_FILE, "r", encoding="utf-8") as f:
            content = f.read()
            print(content)
    else:
        content = " # "
    with open(DONE_FILE, "w", encoding="utf-8") as f:
        f.write(f"{done_indexes}#{content}")
    print(f"{done_indexes}#{content}")


def past_cutoff():
    """Check if current time is past cutoff."""
    cutoff_time = datetime.now().replace(hour=CUTOFF_HOUR, minute=CUTOFF_MINUTE, second=0, microsecond=0)
    return datetime.now() > cutoff_time


# =====================
# MAIN LOOP
# =====================
def main():
    url = "https://docs.google.com/spreadsheets/d/1J1uCKp44qtev4ajTcZEHl5-tNKSPa-ZC4XC0_-45bQM/gviz/tq?tqx=out:csv"
    df = pd.read_csv(url)


    while True:
    # for b in range(1):
        if past_cutoff():
            print("[INFO] Cutoff reached. Stopping.")
            break

        for idx in range(len(df)):

            if past_cutoff():
                print("[INFO] Cutoff reached mid-batch. Stopping.")
                break
            done_indexes = load_done_indexes()

            print(f"Total links: {len(df)}, Already done: {len(done_indexes)}")
            print(done_indexes)
            if str(idx) in done_indexes:
                continue

            row = df.iloc[idx]
            print(f"[{idx}] Downloading: {row['URL']}")

            try:
                Download(row["Path"], row["URL"], row.get("Format"))
                # print(row["Path"], row["URL"], row["Format"])
            except Exception as e:
                print(f"[ERROR] Standard download failed: {e}")
                print("[INFO] Trying Gett() fallback...")
                try:
                    form = Gett(row["URL"])
                    Download(row["Path"], row["URL"], form)
                except Exception as e2:
                    print(f"[FATAL] Fallback also failed: {e2}")
                    continue  # Skip this one

            save_done_indexes(idx)
            print(f"[OK] Finished {idx} | Total done: {len(done_indexes)}")

        if past_cutoff():
            break
        print(f"[SLEEP] Waiting {SLEEP_INTERVAL // 60} min...")
        time.sleep(SLEEP_INTERVAL)

    print("[DONE] All eligible downloads completed.")
    done_indexes = load_done_indexes()
    print(f"Processed indexes: {sorted(done_indexes)}")


if __name__ == "__main__":
    print(int(f"{((23 - datetime.now().hour) * 60 * 60) + ((60 - datetime.now().minute) * 60) + (60 - datetime.now().second)}"))
    time.sleep(int(f"{((23 - datetime.now().hour) * 60 * 60) + ((60 - datetime.now().minute) * 60) + (60 - datetime.now().second)}"))
    # for i in range(int(f"{((23 - datetime.now().hour) * 60 * 60) + ((60 - datetime.now().minute) * 60) + (60 - datetime.now().second)}")):
    #     print(int(f"{((23 - datetime.now().hour) * 60 * 60) + ((60 - datetime.now().minute) * 60) + (60 - datetime.now().second)}")-i)
    #     time.sleep(1)
    main()
