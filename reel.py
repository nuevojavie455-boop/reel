import os, glob, math, random, subprocess, asyncio, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, SR = 1080, 1920, 30, 44100
ORO, BLANCO = (242, 205, 126), (255, 255, 255)

# cita: gancho, parte 1, parte 2, oración, pregunta
V = {
 "Salmos 30:5": ("¿Has llorado en silencio esta noche?",
   "Porque un momento será su ira, pero su favor dura toda la vida.",
   "Por la noche durará el lloro, y a la mañana vendrá la alegría.",
   "Señor, hoy te entrego mi tristeza. Ayúdame a descansar y a esperar tu alegría. Amén.",
   "¿Por quién oramos hoy?"),
 "Salmos 66:18-19": ("¿Sientes que tu oración no llega?",
   "Si en mi corazón hubiese yo mirado a la iniquidad, el Señor no me habría escuchado.",
   "Mas ciertamente me escuchó Dios; atendió a la voz de mi súplica.",
   "Señor, limpia mi corazón y escucha mi súplica. Confío en ti. Amén.",
   "¿Qué le quieres pedir hoy a Dios?"),
 "Jeremías 29:13": ("¿Sientes a Dios lejos?",
   "Y me buscaréis y me hallaréis,",
   "porque me buscaréis de todo vuestro corazón.",
   "Señor, hoy te busco con todo mi corazón. Déjame sentir que estás cerca. Amén.",
   "¿Cuándo has sentido a Dios más cerca?"),
 "Mateo 7:7": ("¿Llevas tiempo esperando una respuesta?",
   "Pedid, y se os dará; buscad, y hallaréis;",
   "llamad, y se os abrirá.",
   "Señor, hoy vuelvo a tocar tu puerta. Dame fe para seguir pidiendo y paciencia para esperar. Amén.",
   "¿Qué puerta esperas que se abra?"),
 "1 Juan 4:11": ("¿Te cuesta amar a alguien últimamente?",
   "Amados, si Dios nos ha amado así,",
   "debemos también nosotros amarnos unos a otros.",
   "Señor, gracias por amarme. Enséñame a amar a los demás con paciencia y ternura. Amén.",
   "¿A quién quieres bendecir hoy?"),
 "Marcos 11:25": ("¿Cargas una herida que no logras soltar?",
   "Y cuando estéis orando, perdonad, si tenéis algo contra alguno,",
   "para que también vuestro Padre que está en los cielos os perdone vuestras ofensas.",
   "Señor, me cuesta perdonar. Sana mi corazón y ayúdame a soltar este peso. Amén.",
   "¿Por qué corazón herido oramos hoy?"),
}
# La versión de Marcos conserva el texto completo
m = list(V["Marcos 11:25"]); m[2] = "para que también vuestro Padre que está en los cielos os perdone a vosotros vuestras ofensas."; V["Marcos 11:25"] = tuple(m)

# raíces de palabras -> (gancho, oración, pregunta)
TEMAS = [
 (("perdon","ofensa"), "¿Cargas una herida que aún duele?", "Señor, sana mi corazón y ayúdame a perdonar como tú me perdonas. Amén.", "¿Por qué corazón herido oramos hoy?"),
 (("llor","trist","angust","quebrant","dolor","consol"), "¿Tu corazón está cansado de llorar?", "Señor, te entrego mi tristeza. Abrázame y devuélveme la alegría. Amén.", "¿Por quién oramos hoy?"),
 (("tem","mied","esfuerz","valient"), "¿El miedo no te deja tranquilo?", "Señor, quita mi temor y dame valor. Sé que caminas conmigo. Amén.", "¿Qué temor le entregas hoy a Dios?"),
 (("paz","descans","acost","sueñ","carga"), "¿Te cuesta encontrar descanso?", "Señor, calma mi mente y dame tu paz. En ti quiero descansar. Amén.", "¿Qué te quita la paz hoy?"),
 (("sana","enferm","salud"), "¿Necesitas que Dios sane algo en ti?", "Señor, pongo en tus manos mi salud y la de los míos. Danos fortaleza. Amén.", "¿Por la salud de quién oramos?"),
 (("amor","amar","amad","amó"), "¿Necesitas sentirte amado?", "Señor, gracias por tu amor. Enséñame a amar como tú. Amén.", "¿A quién quieres bendecir hoy?"),
 (("ped","pid","busc","clam","súplica","orar","orando","llam"), "¿Sigues esperando una respuesta?", "Señor, hoy te busco y te presento mi petición. Dame fe para esperar. Amén.", "¿Qué le quieres pedir hoy a Dios?"),
 (("confí","fe ","camino","esper"), "¿No sabes qué camino tomar?", "Señor, confío en ti. Guía mis decisiones y afirma mis pasos. Amén.", "¿En qué necesitas la guía de Dios?"),
 (("graci","alab","bendi","miserico"), "¿Ya agradeciste hoy?", "Señor, gracias por tu bondad y por cada bendición de este día. Amén.", "¿Por qué le das gracias a Dios hoy?"),
]

def generar(t):
    t = " " + "".join(c if c.isalpha() else " " for c in t.lower()) + " "
    puntos = [sum(t.count(" " + r) for r in tema[0]) for tema in TEMAS]
    if not max(puntos):
        return ("Detente un momento. Esto es para ti.", "Señor, hoy recibo tu palabra. Guarda mi corazón y guía mis pasos. Amén.", "¿Por quién oramos hoy?")
    return TEMAS[puntos.index(max(puntos))][1:]

def dividir(t):
    pal = t.split()
    cand = [i for i in range(2, len(pal)-1) if pal[i-1][-1] in ",;:."] or [len(pal)//2]
    i = min(cand, key=lambda i: abs(len(" ".join(pal[:i])) - len(t)/2))
    return " ".join(pal[:i]), " ".join(pal[i:])

voz = os.getenv("VOZ") or "es-CO-GonzaloNeural"
momento = (os.getenv("MOMENTO") or "general").lower()
momento = {"mañana": "mañana", "noche": "noche"}.get(momento, "general")
texto = " ".join((os.getenv("TEXTO") or "").split())
if texto:
    cita = (os.getenv("CITA") or "").strip() or "La Palabra de hoy"
    p1, p2 = dividir(texto)
    g, o, q = generar(texto)
    gancho = (os.getenv("GANCHO") or "").strip() or g
    oracion = (os.getenv("ORACION") or "").strip() or o
    pregunta = q
    if momento != "general":
        if not os.getenv("GANCHO"):
            gancho = ("Antes de dormir: " if momento == "noche" else "Antes de empezar tu día: ") + gancho
        if not os.getenv("ORACION"):
            oracion = oracion.replace("Señor, ", f"Señor, en esta {momento}, ", 1)
else:
    cita = os.getenv("VERSICULO") or "Salmos 30:5"
    gancho, p1, p2, oracion, pregunta = V[cita]
os.makedirs("salida", exist_ok=True)

def run(*a): subprocess.run(a, check=True)

def leer(path):
    raw = subprocess.run(["ffmpeg","-v","error","-i",path,"-f","f32le","-ac","1","-ar",str(SR),"-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32)

async def tts(texto, path, rate):
    import edge_tts
    for intento in range(3):
        try:
            return await edge_tts.Communicate(texto, voz, rate=rate, pitch="-2Hz").save(path)
        except Exception:
            if intento == 2: raise
            await asyncio.sleep(5)

def narrar(rate):
    textos = [gancho, f"{cita.replace(':', ', versículo ')}. {p1} {p2}", oracion, pregunta]
    res = []
    for i, t in enumerate(textos):
        f = f"salida/v{i}.mp3"
        asyncio.run(tts(t, f, f"{rate:+d}%"))
        res.append(leer(f))
        os.remove(f)
    return res

rate = -4
voces = narrar(rate)
total = sum(len(v)/SR + .45 for v in voces)
if total > 26:
    rate = min(30, int((total/25.5) * (100+rate) - 100) + 1)
    voces = narrar(rate)

durs = [len(v)/SR + .45 for v in voces]
extra = max(0, 20 - sum(durs))
durs[3] += extra
inicios = np.cumsum([0] + durs)
T = float(inicios[-1])

# ---------- Audio ----------
n = int(T*SR)
voz_t = np.zeros(n, np.float32)
for i, v in enumerate(voces):
    a = int((inicios[i] + .15)*SR); b = min(n, a+len(v)); voz_t[a:b] = v[:b-a]
t = np.arange(n)/SR
musica = np.zeros(n)
acordes = [(220,261.63,329.63),(174.61,220,261.63),(130.81,196,329.63),(196,246.94,293.66)]
paso = 6.0
for k in range(int(T/paso)+1):
    env = np.clip(1 - np.abs(t - (k*paso+3))/4.5, 0, 1)**1.5
    for f in acordes[k % 4]:
        musica += env*(np.sin(2*np.pi*f*t) + .4*np.sin(2*np.pi*f*1.003*t) + .12*np.sin(4*np.pi*f*t))
musica /= np.abs(musica).max() + 1e-9
musica *= .11*np.clip(t/1.5,0,1)*np.clip((T-t)/2,0,1)
mezcla = np.clip(voz_t*.95 + musica, -1, 1)
with wave.open("salida/audio.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mezcla*32767).astype(np.int16).tobytes())

# ---------- Fondos ----------
BW, BH = 1188, 2112
def cielo(seed):
    r = np.random.default_rng(seed)
    y = np.linspace(0,1,BH)[:,None,None]
    arriba, abajo, estrellas, montes = {
      "noche": ((8,12,32), [(40,35,70),(70,45,55),(25,50,75)], 260, [(24,22,40),(12,12,24),(5,6,12)]),
      "mañana": ((48,82,128), [(240,160,95),(232,140,125),(225,180,110)], 0, [(92,70,88),(58,48,66),(30,28,40)]),
      "general": ((22,36,70), [(150,90,100),(175,110,80),(70,110,135)], 0, [(48,40,64),(30,26,44),(14,14,24)]),
    }[momento]
    arr = np.array(arriba)*(1-y) + np.array(abajo[seed])*y
    img = Image.fromarray(np.repeat(arr,BW,1).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for _ in range(estrellas):
        x, yy = r.integers(0,BW), r.integers(0,int(BH*.65)); s = int(r.integers(1,4))
        d.ellipse((x,yy,x+s,yy+s), fill=(230,225,210))
    for capa,col in enumerate(montes):
        base = BH*(.74+capa*.08); fase = r.random()*6
        pts = [(x, base + 70*math.sin(x/170+fase) + 30*math.sin(x/61+fase)) for x in range(0,BW+20,20)]
        d.polygon(pts+[(BW,BH),(0,BH)], fill=col)
    return img

def cargar(i):
    fs = sorted(glob.glob(f"imagenes/{i+1}.*"))
    if not fs: return cielo(i)
    im = Image.open(fs[0]).convert("RGB")
    e = max(BW/im.width, BH/im.height)
    im = im.resize((math.ceil(im.width*e), math.ceil(im.height*e)), Image.LANCZOS)
    x, y = (im.width-BW)//2, (im.height-BH)//2
    return im.crop((x,y,x+BW,y+BH))

fondos = [cargar(i) for i in range(3)]

yy, xx = np.mgrid[0:H,0:W]
dist = ((xx-W/2)/(W*.75))**2 + ((yy-H/2)/(H*.7))**2
alfa = np.clip(dist*140, 0, 170) + 80*np.exp(-((yy-700)/480.0)**2) + 25
sombra = Image.new("RGBA",(W,H),(0,0,0,0))
sombra.putalpha(Image.fromarray(np.clip(alfa,0,210).astype(np.uint8)))

# ---------- Texto ----------
def fuente(size):
    fs = glob.glob("/usr/share/fonts/**/EBGaramond12-Regular.*", recursive=True) or glob.glob("/usr/share/fonts/**/DejaVuSerif.ttf", recursive=True)
    return ImageFont.truetype(fs[0], size)

def partir(txt, f, ancho):
    lineas, l = [], ""
    for p in txt.split():
        q = (l+" "+p).strip()
        if f.getlength(q) > ancho and l: lineas.append(l); l = p
        else: l = q
    return lineas + [l]

def capa(bloques, cy=720):
    """bloques: (texto, tamaño, color, visible)"""
    esc = 1.0
    while True:
        filas = []
        for txt, s, col, vis in bloques:
            f = fuente(int(s*esc))
            filas += [(l, f, col, vis, int(s*esc*1.3)) for l in partir(txt, f, 860)]
            filas.append(("", f, col, vis, int(40*esc)))
        alto = sum(x[4] for x in filas[:-1])
        if alto <= 700 or esc < .5: break
        esc -= .05
    texto = Image.new("RGBA",(W,H)); som = Image.new("RGBA",(W,H))
    d, ds = ImageDraw.Draw(texto), ImageDraw.Draw(som)
    y = cy - alto/2
    for l, f, col, vis, h in filas:
        if l and vis:
            ds.text((W/2+3,y+5), l, font=f, fill=(0,0,0,230), anchor="ma")
            d.text((W/2,y), l, font=f, fill=col+(255,), anchor="ma")
        y += h
    return Image.alpha_composite(som.filter(ImageFilter.GaussianBlur(5)), texto)

boton = capa([(pregunta, 82, BLANCO, True)], 680)
d = ImageDraw.Draw(boton)
d.rounded_rectangle((140,1140,940,1240), 50, fill=(0,0,0,150), outline=ORO, width=2)
d.text((540,1190), "Te leemos en comentarios · Síguenos", font=fuente(38), fill=ORO, anchor="mm")

verso = lambda dos: capa([(cita,62,ORO,True), (p1,58,BLANCO,True), (p2,58,BLANCO,dos)])
escenas = [capa([(gancho,88,BLANCO,True)]), verso(False), capa([(oracion,62,BLANCO,True)]), boton]
verso2 = verso(True)
corte = len(p1)/(len(p1)+len(p2))

marca = Image.new("RGBA",(W,H))
ImageDraw.Draw(marca).text((540,250), "O R A C I O N E S   D I A R I A S", font=fuente(34), fill=ORO+(210,), anchor="mm")

random.seed(7)
motas = [(random.random()*W, random.random()*H, random.uniform(2,5), random.uniform(15,45), random.random()*6) for _ in range(35)]
punto = Image.new("L",(24,24),0); ImageDraw.Draw(punto).ellipse((7,7,17,17), fill=170)
punto = punto.filter(ImageFilter.GaussianBlur(3))

def fondo(k, prog):
    i = min(k,2)
    z = 1 + .09*prog if i != 1 else 1.09 - .09*prog
    cw, ch = BW/z, BH/z
    x, y = (BW-cw)/2, (BH-ch)/2
    return fondos[i].resize((W,H), Image.BILINEAR, box=(x,y,x+cw,y+ch))

def progreso(k, tt):
    # la imagen 3 continúa entre las escenas 3 y 4
    a, b = (inicios[2], T) if k >= 2 else (inicios[k], inicios[k+1]+.5)
    return min(1, max(0, (tt-a)/(b-a)))

ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
  "-i","salida/audio.wav","-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p",
  "-af","loudnorm=I=-14:TP=-1.5","-ar","48000","-ac","2","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart","salida/reel.mp4"], stdin=subprocess.PIPE)

muestras = {int((inicios[i] + durs[i]*.8)*FPS): i for i in range(4)}
vista = Image.new("RGB",(1440,640))
for n_f in range(int(T*FPS)):
    tt = n_f/FPS
    k = min(3, int(np.searchsorted(inicios, tt, side="right"))-1)
    local = tt - inicios[k]
    base = fondo(k, progreso(k,tt))
    if k in (1,2) and local < .5:
        base = Image.blend(fondo(k-1, progreso(k-1,tt)), base, local/.5)
    img = base.convert("RGBA"); img.alpha_composite(sombra); img.alpha_composite(marca)
    for x, y, s, vel, fase in motas:
        px = int(x + 18*math.sin(tt*.8+fase)); py = int((y - vel*tt) % H)
        m_ = punto.resize((int(s*6),)*2)
        img.paste((255,214,140), (px,py), m_)
    txt = verso2 if k == 1 and local > durs[1]*(.2+.8*corte) - .2 else escenas[k]
    a = 1.0
    if k > 0: a = min(a, local/.35)
    if k < 3: a = min(a, (durs[k]-local)/.25)
    if a < 1:
        txt = txt.copy(); txt.putalpha(txt.getchannel("A").point(lambda v: int(v*max(0,a))))
    img.alpha_composite(txt)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((140,1500,940,1508), 4, fill=(90,80,65,255))
    d.rounded_rectangle((140,1500,148+792*tt/T,1508), 4, fill=ORO+(255,))
    rgb = img.convert("RGB")
    if n_f in muestras: vista.paste(rgb.resize((360,640)), (360*muestras[n_f],0))
    ff.stdin.write(rgb.tobytes())
ff.stdin.close()
if ff.wait(): raise SystemExit("FFmpeg falló")
os.remove("salida/audio.wav")
vista.save("salida/vista_previa.jpg", quality=90)

tema = {"Salmos 30:5":"la tristeza","Salmos 66:18-19":"ser escuchado","Jeremías 29:13":"buscar a Dios",
        "Mateo 7:7":"pedir con fe","1 Juan 4:11":"amar al prójimo","Marcos 11:25":"perdonar"}.get(cita, "hoy")
with open("salida/publicacion.txt","w",encoding="utf-8") as f:
    f.write(f"TÍTULO: Oración para {tema} | {cita}\n\nDESCRIPCIÓN:\n{gancho} Haz una pausa y ora con nosotros con {cita}. 🙏\n{pregunta}\n\n#OracionesDiarias #Oración #{tema.title().replace(' ','')} #Fe #Biblia #Dios\n")

run("ffprobe","-v","error","-show_entries","stream=codec_name,width,height,r_frame_rate:format=duration","salida/reel.mp4")
