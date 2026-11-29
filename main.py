import os
import praw
import dotenv

def main():
    reddit = praw.Reddit(
        client_id=os.environ["CLIENT_ID"],
        client_secret=os.environ["CLIENT_SECRET"],
        refresh_token=os.environ["REFRESH_TOKEN"],
        user_agent=os.environ["API_USER_AGENT"]
    )


if __name__ == "__main__":
    DOTENV_FILE = dotenv.find_dotenv()
    dotenv.load_dotenv(DOTENV_FILE, override=True)

    main()
