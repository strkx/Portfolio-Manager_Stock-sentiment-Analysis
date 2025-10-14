from dotenv import load_dotenv
import os

load_dotenv()

PPLX_API_KEY = os.getenv("PPLX_API_KEY", "")
PPLX_MODEL = os.getenv("PPLX_MODEL", "pplx-70b-chat")
ENV = os.getenv("ENV", "dev")
DHAN_API_KEY = os.getenv("DHAN_API_KEY")