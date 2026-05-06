import io
import base64
import random
import string
from typing import Optional, List

from fastapi import FastAPI, UploadFile, File, Query, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageFilter, ImageDraw, ImageFont
from captcha.image import ImageCaptcha
from openai import OpenAI
import httpx  # untuk download gambar dari URL

# ========== KONFIGURASI GROQ ==========
GROQ_API_KEY = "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"
groq_client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_API_KEY
)

app = FastAPI(title="Discord Bot Backend API", version="2.1")

# ------------- Model -------------
class ChatRequest(BaseModel):
    message: str

class GraphData(BaseModel):
    labels: List[str]
    values: List[float]

# ========== HELPER FUNCTION ==========
async def load_image_from_source(
    file: Optional[UploadFile],
    image_url: Optional[str]
) -> Image.Image:
    """Ambil gambar dari upload file atau URL (prioritas URL jika ada)."""
    if image_url:
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.get(image_url)
                resp.raise_for_status()
                return Image.open(io.BytesIO(resp.content))
            except Exception as e:
                raise HTTPException(400, f"Gagal mendownload gambar dari URL: {str(e)}")
    elif file:
        return Image.open(file.file)
    else:
        raise HTTPException(400, "Harap berikan file upload atau parameter image_url")

def pil_to_bytes(img: Image.Image, fmt="PNG") -> io.BytesIO:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf

# =============================================
#             TEXT ENDPOINTS
# =============================================
@app.get("/")
def root():
    return {"message": "Discord Bot API is running!"}

@app.get("/random-hex-color")
def random_hex_color():
    color = "#{:06x}".format(random.randint(0, 0xFFFFFF))
    return {"color": color}

@app.get("/tebak-tebakan")
def tebak_tebakan():
    riddles = [
        {"question": "Aku punya kepala, punya leher, tapi tidak punya badan. Apa aku?", "answer": "Botol"},
        {"question": "Semakin banyak diambil, semakin besar aku. Apakah aku?", "answer": "Lubang"},
        {"question": "Aku bisa dipecahkan tanpa disentuh. Siapa aku?", "answer": "Janji"},
        {"question": "Aku berjalan tanpa kaki, aku menangis tanpa mata. Apa aku?", "answer": "Awan"},
        {"question": "Masuk satu lubang, keluar tiga lubang. Apakah itu?", "answer": "Kaos (kepala & dua tangan)"},
    ]
    return random.choice(riddles)

@app.get("/quote")
def quote():
    quotes = [
        {"quote": "Hidup adalah perjalanan, nikmati setiap langkahnya.", "author": "Anonim"},
        {"quote": "Kesuksesan bukan akhir, kegagalan bukan kehancuran.", "author": "Winston Churchill"},
        {"quote": "Jangan tunda sampai besok apa yang bisa kamu kerjakan hari ini.", "author": "Benjamin Franklin"},
    ]
    return random.choice(quotes)

@app.get("/joke")
def joke():
    jokes = [
        "Kenapa ayam menyeberang jalan? Karena ada restoran KFC di seberang.",
        "Komputer kalau tidur mimpi apa? Mimpi ter-‘Windows’-kan.",
        "Ikan apa yang bisa terbang? Lele-potter.",
    ]
    return {"joke": random.choice(jokes)}

@app.get("/fact")
def fact():
    facts = [
        "Madu tidak pernah basi.",
        "Jantung udang terletak di kepalanya.",
        "Kucing tidak bisa merasakan rasa manis.",
    ]
    return {"fact": random.choice(facts)}

@app.post("/chat")
def chat_with_groq(req: ChatRequest):
    try:
        response = groq_client.chat.completions.create(
            model="llama3-8b-8192",
            messages=[{"role": "user", "content": req.message}],
            temperature=0.7
        )
        reply = response.choices[0].message.content
        return {"response": reply}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal terhubung ke Groq: {str(e)}")

@app.get("/reverse")
def reverse_text(text: str = Query(...)):
    return {"result": text[::-1]}

@app.get("/base64-encode")
def base64_encode(text: str = Query(...)):
    encoded = base64.b64encode(text.encode()).decode()
    return {"encoded": encoded}

@app.get("/base64-decode")
def base64_decode(encoded: str = Query(...)):
    try:
        decoded = base64.b64decode(encoded).decode()
        return {"decoded": decoded}
    except Exception:
        raise HTTPException(400, "String base64 tidak valid")

@app.get("/uppercase")
def uppercase(text: str = Query(...)):
    return {"result": text.upper()}

@app.get("/lowercase")
def lowercase(text: str = Query(...)):
    return {"result": text.lower()}

@app.get("/word-count")
def word_count(text: str = Query(...)):
    return {"word_count": len(text.split())}

@app.get("/palindrome-check")
def palindrome_check(text: str = Query(...)):
    cleaned = ''.join(c.lower() for c in text if c.isalnum())
    return {"is_palindrome": cleaned == cleaned[::-1]}

@app.get("/random-number")
def random_number(min_val: int = 1, max_val: int = 100):
    return {"number": random.randint(min_val, max_val)}

@app.get("/coin-flip")
def coin_flip():
    return {"result": random.choice(["heads", "tails"])}

@app.get("/dice-roll")
def dice_roll(dice: str = "1d6"):
    try:
        num, sides = map(int, dice.lower().split('d'))
        rolls = [random.randint(1, sides) for _ in range(num)]
        return {"rolls": rolls, "total": sum(rolls)}
    except:
        raise HTTPException(400, "Format dice tidak valid, contoh: 2d6")

# =============================================
#            IMAGE ENDPOINTS (dengan URL option)
# =============================================

@app.post("/image/filter")
async def apply_filter(
    filter_type: str = Query(..., description="BLUR, CONTOUR, SHARPEN, GRAYSCALE, SEPIA, dll"),
    image_url: Optional[str] = Query(None, description="URL gambar (alternatif upload)"),
    file: UploadFile = File(None)
):
    img = await load_image_from_source(file, image_url)
    ft = filter_type.upper()
    if ft == "BLUR":
        img = img.filter(ImageFilter.BLUR)
    elif ft == "CONTOUR":
        img = img.filter(ImageFilter.CONTOUR)
    elif ft == "DETAIL":
        img = img.filter(ImageFilter.DETAIL)
    elif ft == "EDGE_ENHANCE":
        img = img.filter(ImageFilter.EDGE_ENHANCE)
    elif ft == "EDGE_ENHANCE_MORE":
        img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
    elif ft == "EMBOSS":
        img = img.filter(ImageFilter.EMBOSS)
    elif ft == "FIND_EDGES":
        img = img.filter(ImageFilter.FIND_EDGES)
    elif ft == "SHARPEN":
        img = img.filter(ImageFilter.SHARPEN)
    elif ft == "SMOOTH":
        img = img.filter(ImageFilter.SMOOTH)
    elif ft == "SMOOTH_MORE":
        img = img.filter(ImageFilter.SMOOTH_MORE)
    elif ft == "GRAYSCALE":
        img = img.convert("L")
    elif ft == "SEPIA":
        gray = img.convert("L")
        sepia = Image.new("RGB", img.size)
        pixels = sepia.load()
        gray_pix = gray.load()
        for y in range(img.height):
            for x in range(img.width):
                g = gray_pix[x, y]
                r = min(int(g * 1.2), 255)
                g_val = min(int(g * 0.9), 255)
                b_val = min(int(g * 0.7), 255)
                pixels[x, y] = (r, g_val, b_val)
        img = sepia
    else:
        raise HTTPException(400, f"Filter '{filter_type}' tidak dikenal.")
    buf = pil_to_bytes(img)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/image/crop")
async def crop_image(
    x: int, y: int, width: int, height: int,
    image_url: Optional[str] = Query(None),
    file: UploadFile = File(None)
):
    img = await load_image_from_source(file, image_url)
    if x < 0 or y < 0 or x+width > img.width or y+height > img.height:
        raise HTTPException(400, "Area crop di luar batas gambar")
    cropped = img.crop((x, y, x+width, y+height))
    buf = pil_to_bytes(cropped)
    return StreamingResponse(buf, media_type="image/png")

@app.get("/captcha")
def generate_captcha(format: Optional[str] = "image"):
    chars = string.ascii_uppercase + string.digits
    code = ''.join(random.choice(chars) for _ in range(6))
    image_captcha = ImageCaptcha(width=280, height=90)
    img = image_captcha.generate_image(code)
    if format == "json":
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        return {"image_base64": b64, "code": code}
    else:
        buf = pil_to_bytes(img)
        return StreamingResponse(buf, media_type="image/png")

@app.post("/graph/bar")
def graph_bar(data: GraphData):
    plt.figure(figsize=(8, 5))
    plt.bar(data.labels, data.values, color='skyblue')
    plt.title("Bar Chart")
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/graph/line")
def graph_line(data: GraphData):
    plt.figure(figsize=(8, 5))
    plt.plot(data.labels, data.values, marker='o', color='green')
    plt.title("Line Chart")
    plt.grid(True)
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/graph/pie")
def graph_pie(data: GraphData):
    plt.figure(figsize=(6, 6))
    plt.pie(data.values, labels=data.labels, autopct='%1.1f%%', startangle=90)
    plt.title("Pie Chart")
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/image/resize")
async def resize_image(
    width: int, height: int,
    image_url: Optional[str] = Query(None),
    file: UploadFile = File(None)
):
    img = await load_image_from_source(file, image_url)
    resized = img.resize((width, height), Image.LANCZOS)
    buf = pil_to_bytes(resized)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/image/rotate")
async def rotate_image(
    angle: float = Query(0),
    image_url: Optional[str] = Query(None),
    file: UploadFile = File(None)
):
    img = await load_image_from_source(file, image_url)
    rotated = img.rotate(angle, expand=True)
    buf = pil_to_bytes(rotated)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/image/flip")
async def flip_image(
    direction: str = Query("horizontal", regex="^(horizontal|vertical)$"),
    image_url: Optional[str] = Query(None),
    file: UploadFile = File(None)
):
    img = await load_image_from_source(file, image_url)
    if direction == "horizontal":
        flipped = img.transpose(Image.FLIP_LEFT_RIGHT)
    else:
        flipped = img.transpose(Image.FLIP_TOP_BOTTOM)
    buf = pil_to_bytes(flipped)
    return StreamingResponse(buf, media_type="image/png")

@app.post("/image/text-overlay")
async def text_overlay(
    text: str = Query(..., description="Teks overlay"),
    x: int = 10, y: int = 10,
    size: int = 24,
    color: str = "white",
    image_url: Optional[str] = Query(None),
    file: UploadFile = File(None)
):
    img = await load_image_from_source(file, image_url)
    img = img.convert("RGBA")
    overlay = Image.new("RGBA", img.size, (255,255,255,0))
    draw = ImageDraw.Draw(overlay)
    try:
        font = ImageFont.truetype("arial.ttf", size)
    except:
        font = ImageFont.load_default()
    draw.text((x, y), text, fill=color, font=font)
    combined = Image.alpha_composite(img, overlay)
    buf = pil_to_bytes(combined)
    return StreamingResponse(buf, media_type="image/png")
