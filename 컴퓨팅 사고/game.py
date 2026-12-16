# -*- coding: utf-8 -*-
"""
광부 vs 두더지 - 동굴 탈출 (pygame)  ※ 난이도 HIGH 개선판

표시 규칙(주석):  [기존 유지] 기존 기능 / [개선] 기존 기능을 고친 부분 / [신규] 새로 추가한 기능

[에셋]  이 파일과 같은 폴더(하위 폴더 포함)의 png / mp3 를 이름으로 자동 탐색합니다.
        (공백, 언더바, 대소문자 무시)  없는 파일이 있어도 임시 도형/무음으로 계속 실행됩니다.
[조작]  Space: 점프 / 마우스 왼쪽: 곡괭이 / R: 다시 시작 / ESC: 종료
"""
import os
import sys
import math
import random
import unicodedata

import pygame

# ======================================================================
#  설정값
# ======================================================================
WIDTH, HEIGHT = 960, 540
FPS = 60
TILE = 64
CEIL_H = 70
GROUND_Y = 430
LAVA_Y = GROUND_Y + 26            # [신규] 용암 표면 높이
METER = 40
MINER_SCREEN_X = 360

DIFFICULTY = "HIGH"              # [신규] "HIGH" / "NORMAL"
PRESETS = {
    "HIGH": dict(hazard=1.0, mole=0.0, collapse_gap=1.0),
    "NORMAL": dict(hazard=0.75, mole=-0.05, collapse_gap=1.4),
}
PRESET = PRESETS.get(DIFFICULTY, PRESETS["HIGH"])

BASE_SPEED = 300
BOOST_MULT = 1.5
BOOST_TIME = 3.0
STUMBLE_TIME = 0.5
STUMBLE_MULT = 0.55
INVINCIBLE_TIME = 1.6

GRAVITY = 2200                    # [수정] 점프를 조금 낮고 짧게 (이전 2000 / -900)
JUMP_V = -840
JUMP_AIR = 2 * abs(JUMP_V) / GRAVITY          # 체공 시간 약 0.76s, 최고 높이 약 160px
JUMP_ANIM_TIME = JUMP_AIR
JUMP_BUFFER = 0.12                # [신규] 점프 입력 선입력 시간(초)
COYOTE_TIME = 0.08                # [신규] 낭떠러지 끝에서 늦게 눌러도 점프 가능한 시간(초)

HB_W, HB_H = 44, 96
MINER_IMG_H = 120

RUN_FRAME_TIME = 0.09
PICK_FRAME_TIME = 0.08
PICK_HIT_FRAME = 1
PICK_REACH = 80

# ---- 두더지 추격 [개선] -------------------------------------------------
MOLE_H = 95
MOLE_MAX_GAP = 400
MOLE_CATCH_GAP = 70
MOLE_WARN_GAP = 210
MOLE_CURVE = [(0, 0.86), (200, 0.90), (500, 0.95), (800, 0.985), (1200, 1.01)]  # 거리(m) -> 속도 배율
CHASE_STAGES = [0, 200, 500, 800]
MOLE2_FROM_STAGE = 1             # 이 단계부터 두더지2 이미지 사용

# ---- 지형 / 생성 ---------------------------------------------------------
SAFE_COLS = 12
MINERAL_TABLE = [("dirt", 0.10), ("stone", 0.05), ("gold", 0.03), ("diamond", 0.01)]
MINERAL_HP = {"dirt": 1, "stone": 1, "gold": 2, "diamond": 3, "wreck": 3}
MINERAL_SCORE = {"dirt": 10, "stone": 20, "gold": 100, "diamond": 300, "wreck": 50}
# [신규] 구간별 위험요소 확률(빈 칸 하나당)
HAZARD_TABLE = [
    {"obstacle": .08, "pit": .05, "stalactite": .04},
    {"obstacle": .07, "pit": .06, "stalactite": .04, "boulder": .035, "spike": .05, "wreck": .03},
    {"obstacle": .05, "pit": .06, "stalactite": .04, "boulder": .035, "spike": .06, "wreck": .04, "combo": .05},
    {"obstacle": .04, "pit": .06, "stalactite": .04, "boulder": .035, "spike": .06, "wreck": .04, "combo": .06, "lava": .03},
]
PIT_LENGTHS = [[2], [2, 2, 3], [2, 3, 3], [2, 3, 3]]     # 점프가 짧아져 4칸 낭떠러지는 제외
SPIKE_COUNTS = [[1], [1, 1, 2], [1, 2, 2], [1, 2, 2]]   # 3개 연속 가시는 제외(안전성 검사 기준)
ZONES = [
    (0, "초입 동굴", "ENTRANCE CAVE", (255, 255, 255)),
    (200, "위험 구역", "DANGER ZONE", (226, 234, 255)),
    (500, "붕괴 구역", "COLLAPSE ZONE", (255, 228, 212)),
    (800, "심층 동굴", "DEEP CAVE", (255, 205, 190)),
]

ITEM_CHANCE = {"gold": 0.35, "diamond": 0.60}
ITEM_WEIGHTS = (0.30, 0.40, 0.30)
ITEM_KINDS = ("life", "speed", "dynamite")
POPUP_TIME = 1.0
DYNAMITE_RANGE = 520

START_LIVES = 3

# ---- [신규] 안전성 검사(점프 가능 여부) -----------------------------------
JUMP_MARGIN = 30                  # 사람이 누를 수 있는 최소 여유(px)
MIN_SEP = 96                      # 위험물 사이 최소 간격(px)
SPIKE_H = 60
SHARD_H = 56
OBST_H = 64

# ---- [신규] 낙하물 / 바위 / 붕괴 -------------------------------------------
STAL_WARN = 1.0
ROCK_WARN = 0.75
FALL_ACC = 2600.0
FALL_T = math.sqrt(2 * (GROUND_Y - CEIL_H) / FALL_ACC)
LEAD = 240                        # 낙하물이 떨어졌을 때 광부와의 거리(px)
BOULDER_SPEED = 480
BOULDER_WARN = 0.8
COLLAPSE_FIRST_M = 540
COLLAPSE_GAP_M = (170, 260)
OMEN_T = 2.8
COLLAPSE_T = 7.0
END_T = 1.2

MINERAL_COLORS = {
    "dirt": [(110, 75, 45), (85, 58, 35)],
    "stone": [(135, 135, 140), (100, 100, 105)],
    "gold": [(245, 205, 50), (205, 160, 30), (150, 110, 30)],
    "diamond": [(120, 230, 250), (210, 250, 255), (80, 190, 230)],
    "wreck": [(120, 85, 50), (90, 62, 36), (110, 110, 112)],
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def interp(curve, x):
    if x <= curve[0][0]:
        return curve[0][1]
    for (x0, y0), (x1, y1) in zip(curve, curve[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return curve[-1][1]


def zone_at(m):
    idx = 0
    for i, z in enumerate(ZONES):
        if m >= z[0]:
            idx = i
    return idx


# ======================================================================
#  파일 찾기 / 이미지 유틸
# ======================================================================
def norm(s):
    s = unicodedata.normalize("NFC", s).lower()
    return "".join(ch for ch in s if ch not in " _-.()[]")


FILE_INDEX = {}


def build_index():
    for root, _d, files in os.walk(BASE_DIR):
        for f in files:
            stem, ext = os.path.splitext(f)
            ext = ext.lower()
            if ext in (".png", ".mp3"):
                FILE_INDEX.setdefault((norm(stem), ext), os.path.join(root, f))


def find_file(names, ext):
    for n in names:
        p = FILE_INDEX.get((norm(n), ext))
        if p:
            return p
    if ext == ".mp3":
        for n in names:
            nn = norm(n)
            for (stem, e), p in FILE_INDEX.items():
                if e == ext and nn in stem:
                    return p
    return None


def placeholder(size, color, label=""):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill((*color, 255))
    pygame.draw.rect(s, (0, 0, 0), s.get_rect(), 2)
    if label:
        s.blit(pygame.font.Font(None, 16).render(label, True, (0, 0, 0)), (3, 3))
    return s


def scale_to(surf, w, h):
    """픽셀아트 선명도를 위해 확대는 nearest, 축소는 smooth."""
    w, h = max(1, int(w)), max(1, int(h))
    sw, sh = surf.get_size()
    if w * h <= sw * sh:
        return pygame.transform.smoothscale(surf, (w, h))
    return pygame.transform.scale(surf, (w, h))


def scale_by(surf, k):
    return scale_to(surf, surf.get_width() * k, surf.get_height() * k)


def fit(surf, mw, mh):
    w, h = surf.get_size()
    return scale_by(surf, min(mw / w, mh / h))


def clean_background(surf):
    """[신규] 이미지가 투명이 아니라 '검정/흰색 배경'으로 저장된 경우 가장자리에서 이어진 배경을 투명으로 바꿈."""
    try:
        w, h = surf.get_size()
        if w < 8 or h < 8:
            return surf
        corners = [surf.get_at(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
        if any(c.a < 200 for c in corners):
            return surf
        c0 = corners[0]
        if any(abs(c.r - c0.r) + abs(c.g - c0.g) + abs(c.b - c0.b) > 40 for c in corners):
            return surf
        ssum = c0.r + c0.g + c0.b
        if not (ssum < 60 or ssum > 700):
            return surf
        mask = pygame.mask.from_threshold(surf, (c0.r, c0.g, c0.b, 255), (14, 14, 14, 255))
        bg = pygame.mask.Mask((w, h))
        for comp in mask.connected_components(50):
            r = comp.get_bounding_rects()[0]
            if r.left <= 0 or r.top <= 0 or r.right >= w or r.bottom >= h:
                bg.draw(comp, (0, 0))
        if bg.count() > 0.92 * w * h or bg.count() == 0:
            return surf
        out = surf.copy()
        cut = bg.to_surface(setcolor=(0, 0, 0, 0), unsetcolor=(255, 255, 255, 255))
        out.blit(cut, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return out
    except Exception:
        return surf


def prepare(surf, clean=True, trim=True):
    if clean:
        surf = clean_background(surf)
    if trim:
        try:
            r = surf.get_bounding_rect(min_alpha=20)
            if r.w > 0 and r.h > 0 and r.size != surf.get_size():
                surf = surf.subsurface(r).copy()
        except Exception:
            pass
    return surf


class Assets:
    def __init__(self):
        build_index()
        self.missing = []

        idle_raw = self.img(["광부 기본1"], (70, 120), (210, 170, 60), "idle1", trim=False)
        k = MINER_IMG_H / idle_raw.get_height()
        sc = lambda s: scale_by(s, k)
        self.miner_idle = sc(idle_raw)
        self.miner_run = [sc(self.img([f"광부 달리기{i}"], (70, 120), (230, 190, 70), f"run{i}", trim=False)) for i in range(1, 5)]
        self.miner_jump = [sc(self.img([f"광부 점프{i}"], (70, 120), (90, 190, 230), f"jump{i}", trim=False)) for i in range(1, 6)]
        self.miner_pick = [sc(self.img([f"광부 곡괭이{i}"], (90, 120), (230, 130, 70), f"pick{i}", trim=False)) for i in range(1, 4)]
        self.miner_speed = [sc(self.img([f"광부 신속{i}"], (70, 120), (120, 220, 255), f"fast{i}", trim=False)) for i in range(1, 3)]  # [신규]
        self.miner_dead = sc(self.img(["광부 게임오버", "게임오버"], (110, 80), (200, 60, 60), "gameover", trim=False))

        m1 = self.img(["두더지1"], (110, 90), (120, 90, 80), "mole1")
        km = MOLE_H / m1.get_height()
        self.mole1 = scale_by(m1, km)
        self.mole2 = scale_by(self.img(["두더지2"], (110, 90), (170, 100, 90), "mole2"), km)

        def tile(names, col, label):
            return scale_to(self.img(names, (TILE, TILE), col, label, trim=False), TILE, TILE)
        self.minerals = {"dirt": tile(["흙"], (110, 75, 45), "dirt"), "stone": tile(["돌"], (130, 130, 135), "stone"),
                         "gold": tile(["금"], (240, 200, 50), "gold"), "diamond": tile(["다이아몬드"], (120, 230, 250), "diamond")}
        self.items = {
            "life": fit(self.img(["생명 아이템", "생명"], (56, 56), (230, 60, 90), "life"), 56, 56),
            "speed": fit(self.img(["신속 아이템"], (56, 56), (80, 200, 255), "speed"), 56, 56),
            "dynamite": fit(self.img(["다이너마이트"], (56, 56), (200, 50, 30), "dynamite"), 56, 56),
        }
        self.heart = fit(self.items["life"], 30, 30)
        self.speed_fx = fit(self.img(["신속 이펙트"], (110, 90), (120, 220, 255), "speedfx"), 150, 110)
        self.obstacles = [fit(self.img(["장애물1"], (60, 60), (90, 60, 40), "obst1"), TILE + 8, OBST_H),
                          fit(self.img(["장애물2"], (60, 60), (70, 70, 90), "obst2"), TILE + 8, OBST_H)]

        # [신규] 새 장애물 이미지
        stal = self.img(["종유석"], (60, 110), (110, 100, 95), "stalactite")
        self.stal = fit(stal, TILE + 24, 120)
        sh = stal.get_height()
        crop = stal.subsurface((0, int(sh * 0.45), stal.get_width(), sh - int(sh * 0.45))).copy()
        self.shard = fit(pygame.transform.flip(crop, False, True), TILE, SHARD_H)      # 박힌 뒤 위로 솟은 조각
        spike = fit(self.img(["바닥 암석 가시"], (60, 56), (100, 100, 110), "spike"), TILE, SPIKE_H)
        self.spikes = {}
        for n in (1, 2, 3):
            s = pygame.Surface((n * TILE, SPIKE_H), pygame.SRCALPHA)
            for j in range(n):
                s.blit(spike, spike.get_rect(midbottom=(j * TILE + TILE // 2, SPIKE_H)))
            self.spikes[n] = s
        self.boulder = fit(self.img(["굴러오는 바위"], (70, 70), (120, 120, 125), "boulder"), 72, 72)
        self.rock_fall = fit(self.img(["낙하하는 바위"], (60, 80), (120, 110, 105), "rockfall"), 72, 90)
        self.rock_land = fit(self.boulder, 64, 60)
        self.wreck = fit(self.img(["무너진 광산 구조물"], (68, 80), (120, 85, 50), "wreck"), TILE + 4, 80)
        self.lava_raw = self.img(["용암 바닥"], (64, 60), (230, 100, 20), "lava", trim=False)
        self.plat_raw = self.img(["용암 발판"], (128, 80), (90, 70, 60), "platform")
        self.explosion = fit(self.img(["폭발"], (90, 90), (255, 170, 40), "boom"), 160, 160)

        self.bg = self.opt(["배경"])
        self.ground = self.opt(["땅", "바닥"])
        self.ceiling = self.opt(["천장"])

        if self.missing:
            print("[알림] 아래 png 파일을 찾지 못해 임시 도형으로 대체했습니다:")
            for m in self.missing:
                print("   -", m)

    def img(self, names, ph_size, ph_color, label, clean=True, trim=True):
        p = find_file(names, ".png")
        if p:
            try:
                return prepare(pygame.image.load(p).convert_alpha(), clean, trim)
            except Exception:
                pass
        self.missing.append(names[0])
        return placeholder(ph_size, ph_color, label)

    def opt(self, names):
        p = find_file(names, ".png")
        if p:
            try:
                return pygame.image.load(p).convert_alpha()
            except Exception:
                return None
        return None


# ======================================================================
#  [개선] 오디오: 배경음악(music 스트림) + 효과음(전용 채널 예약)
# ======================================================================
class Audio:
    CH = ["boom", "speed", "hit", "jump", "pick", "warn", "collapse", "misc"]

    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.snd = {}
        self.channels = {}
        self.bgm = None
        if not self.ok:
            return
        try:
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(len(self.CH))     # 효과음 전용 채널은 자동할당에서 제외
            self.channels = {n: pygame.mixer.Channel(i) for i, n in enumerate(self.CH)}
        except pygame.error:
            self.ok = False
            return
        for key, names, vol in (("boom", ["폭발"], 0.9), ("speed", ["신속"], 0.8), ("hit", ["장애물"], 0.9),
                                ("jump", ["점프"], 0.5), ("pick", ["곡괭이"], 0.6), ("warn", ["경고"], 0.8),
                                ("collapse", ["붕괴"], 0.9), ("misc", ["획득", "아이템 획득"], 0.7)):
            p = find_file(names, ".mp3")
            if p:
                try:
                    s = pygame.mixer.Sound(p)
                    s.set_volume(vol)
                    self.snd[key] = s
                except pygame.error:
                    print("[알림] 오디오 로드 실패:", p)
            elif key in ("boom", "speed", "hit"):
                print("[알림] 오디오 없음:", names[0])
        self.bgm = find_file(["배경음악", "배경 음악", "bgm"], ".mp3")
        if not self.bgm:
            print("[알림] 오디오 없음: 배경음악")

    def play(self, key):
        s = self.snd.get(key)
        if self.ok and s:
            try:
                self.channels[key].play(s)
            except pygame.error:
                pass

    def music_start(self):
        if self.ok and self.bgm:
            try:
                pygame.mixer.music.load(self.bgm)
                pygame.mixer.music.set_volume(0.45)
                pygame.mixer.music.play(-1)
            except pygame.error:
                pass

    def music_fade(self):
        if self.ok:
            try:
                pygame.mixer.music.fadeout(800)
            except pygame.error:
                pass


# ======================================================================
#  절차적 배경
# ======================================================================
def make_far_bg(w):
    rnd = random.Random(7)
    s = pygame.Surface((w, HEIGHT))
    for y in range(HEIGHT):
        t = y / HEIGHT
        s.fill((int(40 - 18 * t), int(30 - 14 * t), int(28 - 12 * t)), (0, y, w, 1))
    for _ in range(26):
        x = rnd.randint(0, w)
        rw, rh = rnd.randint(80, 220), rnd.randint(50, 160)
        yy = rnd.randint(CEIL_H, GROUND_Y - 20)
        sh = rnd.randint(-10, 8)
        col = (34 + sh, 26 + sh, 23 + sh)
        for off in (-w, 0, w):
            pygame.draw.ellipse(s, col, (x + off - rw // 2, yy - rh // 2, rw, rh))
    return s


def make_near_bg(w):
    s = pygame.Surface((w, HEIGHT), pygame.SRCALPHA)
    for x in (180, 620, 1010):
        pygame.draw.rect(s, (62, 44, 28, 255), (x, CEIL_H, 16, GROUND_Y - CEIL_H))
        pygame.draw.rect(s, (44, 30, 20, 255), (x + 12, CEIL_H, 4, GROUND_Y - CEIL_H))
        pygame.draw.rect(s, (70, 50, 32, 255), (x - 40, CEIL_H + 14, 96, 14))
        pygame.draw.rect(s, (44, 30, 20, 255), (x - 40, CEIL_H + 24, 96, 4))
    return s


def make_ground_tiles():
    tiles = []
    h = HEIGHT - GROUND_Y
    for seed in range(4):
        rnd = random.Random(100 + seed)
        s = pygame.Surface((TILE, h))
        s.fill((64, 46, 34))
        pygame.draw.rect(s, (96, 72, 52), (0, 0, TILE, 8))
        pygame.draw.rect(s, (40, 28, 20), (0, 8, TILE, 3))
        for _ in range(22):
            x, y = rnd.randint(0, TILE - 5), rnd.randint(12, h - 5)
            pygame.draw.rect(s, rnd.choice([(50, 36, 26), (82, 60, 44), (72, 66, 62)]), (x, y, rnd.randint(2, 5), rnd.randint(2, 4)))
        tiles.append(s)
    return tiles


def make_ceiling_tiles():
    tiles = []
    for seed in range(4):
        rnd = random.Random(200 + seed)
        s = pygame.Surface((TILE, CEIL_H))
        s.fill((46, 36, 32))
        pygame.draw.rect(s, (30, 22, 20), (0, CEIL_H - 8, TILE, 8))
        for _ in range(16):
            x, y = rnd.randint(0, TILE - 5), rnd.randint(0, CEIL_H - 10)
            pygame.draw.rect(s, rnd.choice([(36, 28, 25), (58, 46, 40), (64, 60, 58)]), (x, y, rnd.randint(2, 6), rnd.randint(2, 4)))
        tiles.append(s)
    return tiles


def make_stone_button(w, h, mood):
    """[신규] 돌 느낌 버튼 이미지를 코드로 생성. mood: 0 기본 / 1 마우스 올림 / 2 눌림"""
    rnd = random.Random(42)
    base = [(104, 102, 106), (122, 120, 124), (96, 94, 98)][mood]
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((*base, 255))
    for _ in range(420):                                   # 돌 질감
        x, y = rnd.randint(0, w - 6), rnd.randint(0, h - 6)
        d = rnd.randint(-22, 22)
        c = tuple(max(0, min(255, v + d)) for v in base)
        pygame.draw.rect(s, (*c, 255), (x, y, rnd.randint(3, 9), rnd.randint(2, 6)))
    for _ in range(3):                                     # 금
        x, y = rnd.randint(20, w - 20), rnd.randint(8, h // 2)
        pts = [(x, y)]
        for _k in range(4):
            x += rnd.randint(-14, 14)
            y += rnd.randint(8, 16)
            pts.append((x, min(h - 4, y)))
        pygame.draw.lines(s, (58, 56, 60, 255), False, pts, 2)
    pygame.draw.line(s, (170, 168, 172), (6, 4), (w - 8, 4), 3)       # 윗면 하이라이트
    pygame.draw.line(s, (150, 148, 152), (4, 6), (4, h - 8), 3)
    pygame.draw.line(s, (52, 50, 54), (6, h - 4), (w - 4, h - 4), 4)  # 아랫면 그림자
    pygame.draw.line(s, (60, 58, 62), (w - 4, 6), (w - 4, h - 4), 4)
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=16)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.rect(s, (30, 28, 32, 255), (0, 0, w, h), 3, border_radius=16)
    return s


def make_radial(color, power, strength, sw=96, sh=54):
    """가장자리가 진해지는 화면 오버레이(비네팅/경고 테두리 공용)."""
    s = pygame.Surface((sw, sh), pygame.SRCALPHA)
    for y in range(sh):
        for x in range(sw):
            dx, dy = (x - sw / 2) / (sw / 2), (y - sh / 2) / (sh / 2)
            d = min(1.0, math.sqrt(dx * dx + dy * dy) / 1.25)
            s.set_at((x, y), (*color, int(strength * (d ** power))))
    return pygame.transform.smoothscale(s, (WIDTH, HEIGHT))


# ======================================================================
#  게임 오브젝트
# ======================================================================
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "grav")

    def __init__(self, x, y, vx, vy, life, color, size, grav=900):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.grav = color, size, grav

    def update(self, dt):
        self.life -= dt
        self.vy += self.grav * dt
        self.x += self.vx * dt
        self.y += self.vy * dt


class Mineral:
    """[기존 유지] 흙/돌/금/다이아 + [신규] 무너진 광산 구조물(wreck)도 같은 '부술 수 있는 블록'으로 처리."""

    def __init__(self, kind, col, img=None):
        self.kind = kind
        self.hp = MINERAL_HP[kind]
        self.hits = 0
        if kind == "wreck" and img is not None:
            w, h = img.get_size()
            self.rect = pygame.Rect(col * TILE + (TILE - w) // 2, GROUND_Y - h, w, h)
        else:
            self.rect = pygame.Rect(col * TILE, GROUND_Y - TILE, TILE, TILE)
        self.cracks = []
        rw, rh = self.rect.size
        for _ in range(6):
            pts = [(rw // 2 + random.randint(-6, 6), rh // 2 + random.randint(-6, 6))]
            ang = random.uniform(0, 6.283)
            for _s in range(3):
                ang += random.uniform(-0.6, 0.6)
                px, py = pts[-1]
                ln = random.randint(10, 18)
                pts.append((px + math.cos(ang) * ln, py + math.sin(ang) * ln))
            self.cracks.append(pts)


class Obstacle:
    """피해를 주는 고정 장애물: 일반 장애물 / 바닥 가시 / 박힌 종유석 조각 / 떨어진 바위."""

    def __init__(self, kind, img, rect, hit, ttl=None):
        self.kind, self.img, self.rect, self.hit, self.ttl = kind, img, rect, hit, ttl

    @property
    def height(self):
        return GROUND_Y - self.hit.top


class Falling:
    """[신규] 종유석 / 붕괴 바위: 경고(그림자) -> 낙하 -> 바닥에 박힘."""

    def __init__(self, kind, x, img, land_img, warn):
        self.kind, self.x, self.img, self.land_img, self.warn = kind, x, img, land_img, warn
        self.state = "idle" if kind == "stalactite" else "warn"
        self.t = 0.0
        self.vy = 0.0
        self.bottom = CEIL_H
        lw, lh = land_img.get_size()
        self.land_rect = pygame.Rect(int(x - lw / 2), GROUND_Y - lh, lw, lh)

    def body_rect(self):
        w, h = self.img.get_size()
        return pygame.Rect(int(self.x - w / 2), int(self.bottom - h), w, h)


class Boulder:
    """[신규] 오른쪽에서 굴러오는 바위."""

    def __init__(self, x):
        self.x = x
        self.angle = 0.0

    def rect(self):
        return pygame.Rect(int(self.x - 30), GROUND_Y - 62, 60, 62)


class CaveIn:
    """[신규] 동굴 붕괴 이벤트: 전조 -> 붕괴 -> 종료."""

    def __init__(self, game):
        self.g = game
        self.reset()

    def reset(self):
        self.state = "idle"
        self.t = 0.0
        self.spawn_t = 0.0
        self.next_m = COLLAPSE_FIRST_M

    @property
    def surge(self):
        return 1.08 if self.state == "collapse" else 1.0     # 붕괴 중 두더지 속도 일시 증가

    def update(self, dt):
        g = self.g
        if self.state == "idle":
            if g.meters >= self.next_m and g.zone >= 2 and g.on_ground and not g.near_lava():
                self.state, self.t = "omen", 0.0
                g.add_banner("!! 동굴이 무너진다 !!" if g.kor else "!! CAVE-IN !!", 2.6, (255, 90, 60))
                g.audio.play("warn")
        elif self.state == "omen":
            self.t += dt
            g.set_shake(0.15, 2)
            if random.random() < 0.5:
                g.ceiling_dust(1)
            if self.t >= OMEN_T:
                self.state, self.t, self.spawn_t = "collapse", 0.0, 0.2
                g.audio.play("collapse")
        elif self.state == "collapse":
            self.t += dt
            g.set_shake(0.15, 6)
            g.ceiling_dust(2)
            self.spawn_t -= dt
            if self.spawn_t <= 0:
                self.spawn_t = random.uniform(0.7, 1.1)
                g.try_spawn_rock()
            if self.t >= COLLAPSE_T:
                self.state, self.t = "end", 0.0
        elif self.state == "end":
            self.t += dt
            if self.t >= END_T:
                self.state = "idle"
                self.next_m = g.meters + random.uniform(*COLLAPSE_GAP_M) * PRESET["collapse_gap"]


# ======================================================================
#  [신규] 점프 가능성 검사 (장애물/낭떠러지/용암 배치 안전성)
# ======================================================================
def block_span(L, R, H):
    return {"type": "block", "L": L, "R": R, "H": H}


def pit_span(L, R):
    return {"type": "pit", "L": L, "R": R}


def jump_windows(spans, v=BASE_SPEED):
    wins = []
    for s in spans:
        if s["type"] == "pit":
            wins.append((s["R"] - 36 - v * JUMP_AIR, s["L"] - 8))
        else:
            c = s["H"] + 4
            disc = JUMP_V * JUMP_V - 2 * GRAVITY * c
            if disc <= 0:
                wins.append((1e9, -1e9))
                continue
            sq = math.sqrt(disc)
            r1, r2 = (abs(JUMP_V) - sq) / GRAVITY, (abs(JUMP_V) + sq) / GRAVITY
            wins.append((s["R"] - v * r2, s["L"] - HB_W - v * r1))
    return wins


def jump_plan(spans, v=BASE_SPEED, margin=JUMP_MARGIN, start=-1e9):
    """연속된 위험물을 '점프-착지-점프'로 모두 통과하는 이륙 위치(x) 목록을 반환. 불가능하면 None."""
    spans = sorted(spans, key=lambda s: (s["L"], s["R"]))
    n = len(spans)
    if n == 0:
        return []
    D = v * JUMP_AIR
    wins = jump_windows(spans, v)
    dead = set()

    def rec(i, pos):
        if i >= n:
            return []
        key = (i, int(pos // 6))
        if key in dead:
            return None
        lo, hi = wins[i]
        lo = max(lo + margin / 2, pos)
        hi = hi - margin / 2
        if lo > hi:
            dead.add(key)
            return None
        for k in range(5):
            x0 = lo + (hi - lo) * k / 4
            xl = x0 + D
            j, ok = i, True
            while j < n:
                lo_j, hi_j = wins[j]
                if lo_j <= x0 <= hi_j:
                    j += 1
                    continue
                s = spans[j]
                remain = (xl + 8 < s["L"]) if s["type"] == "pit" else (xl + HB_W + 4 <= s["L"])
                if remain:
                    break
                ok = False
                break
            if ok:
                rest = rec(j, xl)
                if rest is not None:
                    return [x0] + rest
        dead.add(key)
        return None

    return rec(0, start)


def jump_feasible(spans, v=BASE_SPEED, margin=JUMP_MARGIN):
    return jump_plan(spans, v, margin) is not None


class Plan:
    def __init__(self):
        self.minerals, self.obstacles, self.falling = [], [], []
        self.kinds, self.spans, self.triggers = {}, [], []
        self.end_col = 0
        self.lava = None


# ======================================================================
#  게임 본체
# ======================================================================
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self.A = Assets()
        self.audio = Audio()

        kfont = None
        for name in ("malgungothic", "applegothic", "nanumgothic", "nanumbarungothic", "notosanscjkkr",
                     "notosanskr", "notosanscjksc", "gulim", "dotum", "arialunicode"):
            kfont = pygame.font.match_font(name)
            if kfont:
                break
        self.kor = kfont is not None
        self.f_tiny = pygame.font.Font(kfont, 18)
        self.f_small = pygame.font.Font(kfont, 24)
        self.f_mid = pygame.font.Font(kfont, 40)
        self.f_big = pygame.font.Font(kfont, 150)
        self.f_title = pygame.font.Font(kfont, 90)
        self.f_banner = pygame.font.Font(kfont, 52)

        self.BG_W = 1280
        if self.A.bg:
            bh = HEIGHT
            bw = max(1, int(self.A.bg.get_width() * bh / self.A.bg.get_height()))
            one = scale_to(self.A.bg, bw, bh)
            self.far_bg = pygame.Surface((bw * 2, bh))
            self.far_bg.blit(one, (0, 0))
            self.far_bg.blit(pygame.transform.flip(one, True, False), (bw, 0))   # 이음매가 보이지 않게 좌우 반전 이어붙임
            self.near_bg = None
        else:
            self.far_bg = make_far_bg(self.BG_W)
            self.near_bg = make_near_bg(self.BG_W)
        self.ground_tiles = [scale_to(self.A.ground, TILE, HEIGHT - GROUND_Y)] if self.A.ground else make_ground_tiles()
        self.ceil_tiles = [scale_to(self.A.ceiling, TILE, CEIL_H)] if self.A.ceiling else make_ceiling_tiles()
        self.lava_tile = scale_to(self.A.lava_raw, TILE, HEIGHT - LAVA_Y)
        self.plat_cache = {}
        self.vignette = make_radial((0, 0, 0), 2.2, 190)
        self.edge_red = make_radial((220, 20, 10), 2.6, 255)
        self.best = 0
        self.btn_rect = pygame.Rect(0, 0, 320, 88)
        self.btn_rect.center = (WIDTH // 2, 262)
        self.btn_imgs = [make_stone_button(320, 88, m) for m in range(3)]
        self.reset(play_music=False)
        self.state = "menu"                 # [신규] 실행하면 먼저 시작 화면

    # ------------------------------------------------------------------
    def reset(self, play_music=True):
        self.state = "countdown"
        self.count_t = 0.0
        self.go_t = 0.0
        self.time = 0.0
        self.lives = START_LIVES
        self.score = 0
        self.mineral_score = 0

        self.mx = 3 * TILE
        self.start_x = self.mx
        self.my = GROUND_Y - HB_H
        self.vy = 0.0
        self.on_ground = True
        self.jump_t = 0.0
        self.jump_buf = 0.0
        self.coyote = 0.0
        self.anim_t = 0.0
        self.pick_t = -1.0
        self.pick_hit_done = False
        self.blocked = False
        self.speed_now = 0.0

        self.invincible = 0.0
        self.stumble = 0.0
        self.boost = 0.0

        self.mole_x = self.mx + HB_W / 2 - MOLE_MAX_GAP
        self.mole_bob = 0.0
        self.warn_level = 0.0

        self.ckind = []
        self.reserved = {}
        self.reserved_until = 0
        self.minerals, self.obstacles, self.falling, self.boulders = [], [], [], []
        self.boulder_triggers = []
        self.boulder_warn = 0.0
        self.lava_ranges = []
        self.next_lava_col = 0
        self.gen_col = 0

        self.particles, self.explosions, self.popups, self.rings, self.floats = [], [], [], [], []
        self.banners = []
        self.shake_t = self.shake_dur = self.shake_mag = 0.0
        self.zone = 0
        self.tint = [255.0, 255.0, 255.0]
        self.lava_glow = 0.0
        self.speed_lines = [[random.uniform(0, WIDTH), random.uniform(CEIL_H, GROUND_Y), random.uniform(60, 160),
                             random.uniform(900, 1500)] for _ in range(16)]
        self.cavein = CaveIn(self)

        self.generate_ahead()
        if play_music:
            self.audio.music_start()

    def start_game(self):
        """[신규] 시작 버튼: 카운트다운(3-2-1) 후 게임 시작."""
        self.state = "countdown"
        self.count_t = 0.0
        self.audio.music_start()

    # ------------------------------------------------------------------
    @property
    def cam_x(self):
        return self.mx + HB_W / 2 - MINER_SCREEN_X

    @property
    def meters(self):
        return max(0.0, (self.mx - self.start_x) / METER)

    @property
    def chase_stage(self):
        m = self.meters
        st = 0
        for i, s in enumerate(CHASE_STAGES):
            if m >= s:
                st = i
        return st

    @property
    def gap(self):
        return self.mx + HB_W / 2 - self.mole_x

    def kind_of(self, c):
        if c < 0:
            return "ground"
        if c < len(self.ckind):
            return self.ckind[c]
        return self.reserved.get(c, "ground")

    def has_ground(self, c):
        return self.kind_of(c) in ("ground", "plat")

    def set_kind(self, c, k):
        if c < len(self.ckind):
            self.ckind[c] = k
        else:
            self.reserved[c] = k

    def col_meters(self, c):
        return (c * TILE - self.start_x) / METER

    # ------------------------------------------------------------------
    #  [개선] 지형 / 장애물 생성 (조합 패턴 + 안전성 검사)
    # ------------------------------------------------------------------
    def generate_ahead(self):
        self.generate(int((self.cam_x + WIDTH) // TILE) + 8)

    def generate(self, until):
        while self.gen_col <= until:
            i = self.gen_col
            self.gen_col += 1
            if i < SAFE_COLS:
                self.ckind.append("ground")
                continue
            if i in self.reserved:
                self.ckind.append(self.reserved.pop(i))
                continue
            self.ckind.append("ground")
            if i < self.reserved_until:
                continue
            self.roll_event(i)

    def collect_spans(self, x0, x1):
        spans = []
        for m in self.minerals:
            if m.rect.right >= x0 and m.rect.left <= x1:
                spans.append(block_span(m.rect.left, m.rect.right, m.rect.height))
        for o in self.obstacles:
            if o.hit.right >= x0 and o.hit.left <= x1:
                spans.append(block_span(o.hit.left, o.hit.right, o.height))
        for f in self.falling:
            r = f.land_rect
            if r.right >= x0 and r.left <= x1:
                spans.append(block_span(r.left, r.right, r.height))
        c0, c1 = int(x0 // TILE), int(x1 // TILE)
        run = None
        for c in range(c0, c1 + 1):
            if self.kind_of(c) in ("pit", "lava"):
                if run is None:
                    run = c
            elif run is not None:
                spans.append(pit_span(run * TILE, c * TILE))
                run = None
        if run is not None:
            spans.append(pit_span(run * TILE, (c1 + 1) * TILE))
        return spans

    def can_add(self, extra, margin=JUMP_MARGIN):
        """새 위험물을 넣어도 (1) 겹치지 않고 (2) 점프로 통과 가능한지 검사."""
        if not extra:
            return True
        L = min(s["L"] for s in extra)
        R = max(s["R"] for s in extra)
        base = self.collect_spans(L - 1100, R + 500)
        for c in extra:
            for s in base:
                if c["L"] < s["R"] + MIN_SEP and c["R"] + MIN_SEP > s["L"]:
                    return False
        return jump_feasible(base + extra, margin=margin)

    # ---- 계획(Plan) 생성 ------------------------------------------------
    def plan_obstacle(self, col):
        p = Plan()
        t = random.randint(0, 1)
        img = self.A.obstacles[t]
        w, h = img.get_size()
        rect = pygame.Rect(col * TILE + (TILE - w) // 2, GROUND_Y - h, w, h)
        hit = pygame.Rect(rect.left + int(w * .15), rect.top + int(h * .2), int(w * .7), h - int(h * .2))
        o = Obstacle("obstacle", img, rect, hit)
        p.obstacles.append(o)
        p.spans.append(block_span(hit.left, hit.right, o.height))
        p.end_col = col + 1
        return p

    def plan_spike(self, col, n):
        p = Plan()
        img = self.A.spikes[n]
        rect = pygame.Rect(col * TILE, GROUND_Y - SPIKE_H, n * TILE, SPIKE_H)
        hit = pygame.Rect(rect.left + 12, rect.top + 16, rect.w - 24, rect.h - 16)
        o = Obstacle("spike", img, rect, hit)
        p.obstacles.append(o)
        p.spans.append(block_span(hit.left, hit.right, o.height))
        p.end_col = col + n
        return p

    def plan_mineral(self, kind, col):
        p = Plan()
        m = Mineral(kind, col, self.A.wreck if kind == "wreck" else None)
        p.minerals.append(m)
        p.spans.append(block_span(m.rect.left, m.rect.right, m.rect.height))
        p.end_col = col + 1
        return p

    def plan_pit(self, col, n):
        p = Plan()
        for c in range(col, col + n):
            p.kinds[c] = "pit"
        p.spans.append(pit_span(col * TILE, (col + n) * TILE))
        p.end_col = col + n
        return p

    def plan_stalactite(self, col):
        p = Plan()
        x = col * TILE + TILE / 2
        f = Falling("stalactite", x, self.A.stal, self.A.shard, STAL_WARN)
        p.falling.append(f)
        r = f.land_rect
        p.spans.append(block_span(r.left, r.right, r.height))
        p.end_col = col + 1
        return p

    def plan_boulder(self, col):
        p = Plan()
        p.triggers.append(col * TILE)
        p.end_col = col + 13            # 바위가 지나가는 구간은 다른 장애물 없이 비워 둔다
        return p

    def plan_lava(self, col):
        m = self.col_meters(col)
        n_plat = min(4, 1 + int(max(0, m - 800) // 200))
        p = Plan()
        c = col
        for k in range(n_plat + 1):
            gap = 3 if (n_plat >= 2 and random.random() < 0.3) else 2
            for _ in range(gap):
                p.kinds[c] = "lava"
                c += 1
            if k < n_plat:
                for _ in range(2):
                    p.kinds[c] = "plat"
                    c += 1
        p.end_col = c
        p.lava = (col, c)
        run = None
        for cc in range(col, c + 1):
            if p.kinds.get(cc) == "lava":
                run = cc if run is None else run
            elif run is not None:
                p.spans.append(pit_span(run * TILE, cc * TILE))
                run = None
        return p

    COMBOS = [
        [("spike", 0, 2), ("obstacle", 5, 0)],
        [("obstacle", 0, 0), ("pit", 5, 2)],
        [("pit", 0, 2), ("stone", 6, 0)],
        [("spike", 0, 1), ("spike", 4, 1), ("obstacle", 8, 0)],
        [("wreck", 0, 0), ("spike", 6, 2)],
        [("obstacle", 0, 0), ("obstacle", 4, 0)],
    ]

    def plan_combo(self, col, zone):
        combo = random.choice(self.COMBOS if zone >= 2 else self.COMBOS[:3])
        p = Plan()
        for kind, off, par in combo:
            c = col + off
            if kind == "obstacle":
                q = self.plan_obstacle(c)
            elif kind == "spike":
                q = self.plan_spike(c, par)
            elif kind == "pit":
                q = self.plan_pit(c, par)
            elif kind == "wreck":
                q = self.plan_mineral("wreck", c)
            else:
                q = self.plan_mineral(kind, c)
            p.minerals += q.minerals
            p.obstacles += q.obstacles
            p.kinds.update(q.kinds)
            p.spans += q.spans
            p.end_col = max(p.end_col, q.end_col)
        return p

    def commit(self, p):
        self.minerals += p.minerals
        self.obstacles += p.obstacles
        self.falling += p.falling
        self.boulder_triggers += p.triggers
        for c, k in p.kinds.items():
            self.set_kind(c, k)
        if p.lava:
            self.lava_ranges.append(p.lava)
            self.next_lava_col = p.end_col + 50
        self.reserved_until = max(self.reserved_until, p.end_col + (7 if p.lava else 2))    # 용암 뒤는 넉넉히 비움

    def roll_event(self, i):
        zone = zone_at(self.col_meters(i))
        table = list(MINERAL_TABLE) + [(k, v * PRESET["hazard"]) for k, v in HAZARD_TABLE[zone].items()]
        r, acc, kind = random.random(), 0.0, None
        for k, pr in table:
            acc += pr
            if r < acc:
                kind = k
                break
        if kind is None:
            return
        if kind in MINERAL_HP:
            p = self.plan_mineral(kind, i)
        elif kind == "obstacle":
            p = self.plan_obstacle(i)
        elif kind == "pit":
            p = self.plan_pit(i, random.choice(PIT_LENGTHS[zone]))
        elif kind == "spike":
            p = self.plan_spike(i, random.choice(SPIKE_COUNTS[zone]))
        elif kind == "wreck":
            p = self.plan_mineral("wreck", i)
        elif kind == "stalactite":
            p = self.plan_stalactite(i)
        elif kind == "boulder":
            if self.cavein.state != "idle":
                return
            p = self.plan_boulder(i)
        elif kind == "combo":
            p = self.plan_combo(i, zone)
        elif kind == "lava":
            if i < self.next_lava_col or self.col_meters(i) < 800:
                return
            p = self.plan_lava(i)
        else:
            return
        if self.can_add(p.spans, margin=50 if kind == "lava" else JUMP_MARGIN):   # 용암은 더 넉넉한 여유로 검사
            self.commit(p)

    def validate_layout(self, c0, c1):
        """[신규] 디버그/테스트용: 생성된 구간 전체가 점프로 통과 가능한지 슬라이딩 검사."""
        spans = sorted(self.collect_spans(c0 * TILE, c1 * TILE), key=lambda s: s["L"])
        bad = []
        for i in range(len(spans)):
            seg = spans[max(0, i - 3): i + 1]
            if not jump_feasible(seg):
                bad.append(seg[-1])
        return bad

    def near_lava(self):
        c = int((self.mx + HB_W / 2) // TILE)
        return any(self.kind_of(cc) in ("lava", "plat") for cc in range(c - 6, c + 24))

    # ------------------------------------------------------------------
    #  입력
    # ------------------------------------------------------------------
    def handle_event(self, e):
        if self.state == "menu":
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)) or \
                    (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.btn_rect.collidepoint(e.pos)):
                self.start_game()
            return
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if e.key == pygame.K_SPACE and self.state == "play":
                if not self.try_jump():
                    self.jump_buf = JUMP_BUFFER      # [신규] 착지 직전에 눌러도 착지 순간 점프(연속 점프 구간 보조)
            if e.key == pygame.K_r and self.state == "gameover":
                self.reset()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.state == "play" and self.pick_t < 0:
                self.pick_t = 0.0
                self.pick_hit_done = False
                self.audio.play("pick")

    def try_jump(self):
        if self.on_ground or self.coyote > 0:
            self.vy = JUMP_V
            self.on_ground = False
            self.coyote = 0.0
            self.jump_buf = 0.0
            self.jump_t = 0.0
            self.audio.play("jump")
            return True
        return False

    # ------------------------------------------------------------------
    #  업데이트
    # ------------------------------------------------------------------
    def update(self, dt):
        self.time += dt
        self.generate_ahead()
        if self.state == "menu":
            self.mole_bob += dt
        elif self.state == "countdown":
            self.count_t += dt
            self.mole_bob += dt
            if self.count_t >= 3.0:
                self.state = "play"
                self.go_t = 0.7
        elif self.state == "play":
            self.update_play(dt)
        self.update_visuals(dt)

    def in_lava_zone(self):
        """[신규] 용암 구간(앞뒤 여유 포함) 안인지. 이 안에서는 신속 효과가 일시 정지되어 발판 간격이 항상 점프 가능하다."""
        c = int((self.mx + HB_W / 2) // TILE)
        return any(c0 - 3 <= c <= c1 + 1 for c0, c1 in self.lava_ranges)

    @property
    def boosting(self):
        return self.boost > 0 and not self.in_lava_zone()

    def current_speed(self):
        v = BASE_SPEED
        if self.boosting:
            v *= BOOST_MULT
        if self.stumble > 0:
            v *= STUMBLE_MULT
        return v

    def update_play(self, dt):
        self.go_t = max(0.0, self.go_t - dt)
        self.invincible = max(0.0, self.invincible - dt)
        self.stumble = max(0.0, self.stumble - dt)
        if not self.in_lava_zone():
            self.boost = max(0.0, self.boost - dt)
        self.anim_t += dt
        self.mole_bob += dt

        z = zone_at(self.meters)
        if z != self.zone:
            if z > self.zone:
                self.add_banner(ZONES[z][1] if self.kor else ZONES[z][2], 2.6, (255, 220, 120))
            self.zone = z

        if self.pick_t >= 0:
            self.pick_t += dt
            idx = int(self.pick_t / PICK_FRAME_TIME)
            if idx >= PICK_HIT_FRAME and not self.pick_hit_done:
                self.pick_hit_done = True
                self.do_pick_hit()
            if idx >= 3:
                self.pick_t = -1.0

        # --- 가로 이동 (광물/구조물에 막히면 정지) ---
        speed = self.current_speed()
        new_mx = self.mx + speed * dt
        right_now, feet_now = self.mx + HB_W, self.my + HB_H
        self.blocked = False
        for m in self.minerals:
            r = m.rect
            if r.right < self.mx - 5 or r.left > new_mx + HB_W + 5:
                continue
            if feet_now > r.top + 6 and self.my < r.bottom and right_now <= r.left + 2 and new_mx + HB_W > r.left:
                new_mx = min(new_mx, r.left - HB_W)
                self.blocked = True
        self.speed_now = (new_mx - self.mx) / dt if dt > 0 else 0
        self.mx = new_mx

        # --- [개선] 세로 이동: 실제 발 위치(양발) 기준 지지 판정 ---
        was_ground = self.on_ground
        prev_feet = self.my + HB_H
        self.vy += GRAVITY * dt
        self.my += self.vy * dt
        feet = self.my + HB_H
        cands = []
        if self.has_ground(int((self.mx + 8) // TILE)) or self.has_ground(int((self.mx + HB_W - 8) // TILE)):
            cands.append(GROUND_Y)
        for m in self.minerals:
            r = m.rect
            if r.left < self.mx + HB_W - 4 and r.right > self.mx + 4:
                cands.append(r.top)
        land = None
        if self.vy >= 0:
            for y in cands:
                if prev_feet <= y + 2 and feet >= y:
                    land = y if land is None else min(land, y)
        self.jump_buf = max(0.0, self.jump_buf - dt)
        self.coyote = max(0.0, self.coyote - dt)
        if land is not None:
            self.my = land - HB_H
            self.vy = 0.0
            self.on_ground = True
            if self.jump_buf > 0:
                self.try_jump()
        else:
            self.on_ground = False
            if was_ground and 0 <= self.vy < 200:
                self.jump_t = JUMP_ANIM_TIME * 0.6
                self.coyote = COYOTE_TIME
        if not self.on_ground:
            self.jump_t += dt

        # --- 낭떠러지 / 용암 ---
        center_kind = self.kind_of(int((self.mx + HB_W / 2) // TILE))
        if center_kind == "lava" and not self.on_ground and self.my + HB_H > GROUND_Y + 18:
            self.on_fall("lava")
        elif self.my + HB_H > GROUND_Y + 40:
            self.on_fall("pit")
        if self.state != "play":
            return

        # --- 고정 장애물 충돌 ---
        if self.invincible <= 0:
            hb = pygame.Rect(int(self.mx), int(self.my), HB_W, HB_H).inflate(-6, -6)
            for o in self.obstacles:
                if hb.colliderect(o.hit):
                    self.hurt(stumble=True)
                    break
            if self.state != "play":
                return

        self.update_hazards(dt)
        if self.state != "play":
            return
        self.cavein.update(dt)
        self.update_mole(dt)
        if self.state != "play":
            return

        left_edge = self.cam_x - 250
        self.minerals = [m for m in self.minerals if m.rect.right > left_edge]
        self.obstacles = [o for o in self.obstacles if o.rect.right > left_edge]
        self.lava_ranges = [r for r in self.lava_ranges if r[1] * TILE > left_edge]
        self.score = self.mineral_score + int(self.meters)
        self.best = max(self.best, self.score)

    # ------------------------------------------------------------------
    #  [신규] 낙하물 / 굴러오는 바위
    # ------------------------------------------------------------------
    def update_hazards(self, dt):
        cx = self.mx + HB_W / 2
        v = self.current_speed()
        hb = pygame.Rect(int(self.mx), int(self.my), HB_W, HB_H).inflate(-10, -10)

        for f in self.falling[:]:
            if f.state == "idle":
                if f.x - cx <= v * (f.warn + FALL_T) + LEAD:
                    f.state, f.t = "warn", 0.0
                    self.audio.play("warn")
            elif f.state == "warn":
                f.t += dt
                if random.random() < 0.4:
                    self.particles.append(Particle(f.x + random.uniform(-20, 20), CEIL_H + 4, random.uniform(-15, 15),
                                                   0, 0.6, (110, 100, 95), random.randint(2, 4), grav=900))
                if f.t >= f.warn:
                    f.state, f.vy, f.bottom = "fall", 0.0, CEIL_H
            else:
                f.vy += FALL_ACC * dt
                f.bottom += f.vy * dt
                if self.invincible <= 0 and f.body_rect().inflate(-18, -10).colliderect(hb):
                    self.hurt(stumble=True)
                    if self.state != "play":
                        return
                if f.bottom >= GROUND_Y:
                    self.land_falling(f)

        for tx in self.boulder_triggers[:]:
            if cx >= tx:
                self.boulder_triggers.remove(tx)
                if self.cavein.state == "idle" and self.boulder_warn <= 0 and not self.boulders:
                    self.boulder_warn = BOULDER_WARN
                    self.audio.play("warn")
        if self.boulder_warn > 0:
            self.boulder_warn -= dt
            if self.boulder_warn <= 0:
                self.boulders.append(Boulder(self.cam_x + WIDTH + 70))
        for b in self.boulders[:]:
            b.x -= BOULDER_SPEED * dt
            b.angle += math.degrees(BOULDER_SPEED / 34.0) * dt
            r = b.rect()
            hit_solid = any(r.colliderect(m.rect) for m in self.minerals) or any(r.colliderect(o.hit) for o in self.obstacles)
            if hit_solid:
                self.shatter_boulder(b)
            elif self.invincible <= 0 and r.inflate(-8, -8).colliderect(hb):
                self.shatter_boulder(b)
                self.hurt(stumble=True)
                if self.state != "play":
                    return
            elif b.x < self.cam_x - 120:
                self.boulders.remove(b)

        for o in self.obstacles[:]:
            if o.ttl is not None:
                o.ttl -= dt
                if o.ttl <= 0:
                    self.obstacles.remove(o)
                    self.burst(o.rect.centerx, o.rect.centery, MINERAL_COLORS["stone"], 10)

    def land_falling(self, f):
        self.falling.remove(f)
        r = f.land_rect
        hit = pygame.Rect(r.left + 10, r.top + 12, r.w - 20, r.h - 12)
        self.obstacles.append(Obstacle("shard" if f.kind == "stalactite" else "rock", f.land_img, r, hit,
                                       ttl=None if f.kind == "stalactite" else 7.0))
        self.burst(f.x, GROUND_Y, MINER_STONE, 16)
        self.set_shake(0.18, 3)

    def shatter_boulder(self, b):
        if b in self.boulders:
            self.boulders.remove(b)
        self.burst(b.x, GROUND_Y - 30, MINERAL_COLORS["stone"], 22)
        self.set_shake(0.15, 3)

    def try_spawn_rock(self):
        """[신규] 붕괴 바위 낙하 위치 선정: 다른 위험물과 겹치지 않고 점프로 통과 가능한 곳만 허용."""
        cx = self.mx + HB_W / 2
        v = self.current_speed()
        for _ in range(5):
            x = cx + v * (ROCK_WARN + FALL_T) + LEAD + random.uniform(0, 180)
            c = int(x // TILE)
            if c + 3 >= self.gen_col:
                continue
            if any(self.kind_of(cc) != "ground" for cc in range(c - 3, c + 4)):
                continue
            span = [block_span(x - 30, x + 30, 60)]
            if self.can_add(span):
                self.falling.append(Falling("rock", x, self.A.rock_fall, self.A.rock_land, ROCK_WARN))
                return

    # ------------------------------------------------------------------
    #  [개선] 두더지 추격
    # ------------------------------------------------------------------
    def update_mole(self, dt):
        mult = interp(MOLE_CURVE, self.meters) + PRESET["mole"]
        mole_v = BASE_SPEED * mult * self.cavein.surge
        self.mole_x += mole_v * dt
        center = self.mx + HB_W / 2
        self.mole_x = max(self.mole_x, center - MOLE_MAX_GAP)
        gap = center - self.mole_x
        target = max(0.0, min(1.0, (MOLE_WARN_GAP - gap) / (MOLE_WARN_GAP - MOLE_CATCH_GAP)))
        self.warn_level += (target - self.warn_level) * min(1.0, 6 * dt)

        if gap <= MOLE_CATCH_GAP:
            if self.invincible > 0:
                self.mole_x = center - MOLE_CATCH_GAP
            else:
                self.hurt(stumble=False, shake=7)
                if self.state == "play":
                    self.mole_x = center - MOLE_MAX_GAP * 0.8

    def chase_danger(self):
        return max(0.0, min(1.0, 1 - (self.gap - MOLE_CATCH_GAP) / (MOLE_MAX_GAP - MOLE_CATCH_GAP)))

    # ------------------------------------------------------------------
    def hurt(self, stumble, shake=5):
        self.lives -= 1
        self.audio.play("hit")
        self.set_shake(0.3, shake)
        if self.lives <= 0:
            self.game_over()
            return
        self.invincible = INVINCIBLE_TIME
        if stumble:
            self.stumble = STUMBLE_TIME

    def on_fall(self, cause):
        self.lives -= 1
        self.set_shake(0.3, 4)
        if cause == "lava":
            self.audio.play("hit")
            self.burst(self.mx + HB_W / 2, LAVA_Y, [(255, 150, 30), (255, 80, 20), (255, 220, 80)], 24, up=500)
        if self.lives <= 0:
            self.game_over()
            return
        c = int((self.mx + HB_W / 2) // TILE)
        for _ in range(80):
            self.generate(c + 8)
            ok = self.has_ground(c) and self.has_ground(c + 1) and self.kind_of(c - 1) not in ("lava", "plat") or \
                (self.kind_of(c) == "plat" and self.has_ground(c + 1))
            if ok:
                zone_rect = pygame.Rect(c * TILE, GROUND_Y - 150, HB_W + 160, 150)
                if not any(m.rect.colliderect(zone_rect) for m in self.minerals) and \
                        not any(o.rect.colliderect(zone_rect) for o in self.obstacles):
                    break
            c += 1
        self.mx = c * TILE + 4
        self.my = GROUND_Y - HB_H
        self.vy = -200.0
        self.on_ground = False
        self.jump_t = 0.0
        self.invincible = INVINCIBLE_TIME
        self.stumble = 0.0
        self.burst(self.mx + HB_W / 2, GROUND_Y, [(110, 80, 55), (86, 62, 42)], 14)

    def game_over(self):
        self.state = "gameover"
        self.pick_t = -1.0
        self.best = max(self.best, self.score)
        self.audio.music_fade()

    # ------------------------------------------------------------------
    #  곡괭이 / 광물 / 아이템
    # ------------------------------------------------------------------
    def do_pick_hit(self):
        reach = pygame.Rect(int(self.mx + HB_W - 10), int(self.my), PICK_REACH + 10, HB_H)
        best = None
        for m in self.minerals:
            if m.rect.colliderect(reach) and (best is None or m.rect.left < best.rect.left):
                best = m
        if best:
            self.hit_mineral(best)

    def hit_mineral(self, m):
        m.hits += 1
        broke = m.hits >= m.hp
        self.burst(m.rect.centerx, m.rect.centery, MINERAL_COLORS[m.kind], 26 if broke else 8)
        if broke:
            if m in self.minerals:
                self.minerals.remove(m)
            pts = MINERAL_SCORE[m.kind]
            self.mineral_score += pts
            self.add_float(m.rect.centerx, m.rect.top, f"+{pts}", (255, 240, 150))
            self.set_shake(0.1, 2)
            if m.kind in ITEM_CHANCE and random.random() < ITEM_CHANCE[m.kind]:
                self.spawn_item(m.rect.centerx, m.rect.centery)

    def spawn_item(self, x, y):
        kind = random.choices(ITEM_KINDS, weights=ITEM_WEIGHTS)[0]
        self.popups.append({"kind": kind, "x": x, "y": y, "t": 0.0})
        colors = {"life": (255, 90, 120), "speed": (110, 220, 255), "dynamite": (255, 170, 50)}
        labels = {"life": ("생명 +1", "+1 LIFE"), "speed": ("신속!", "SPEED!"), "dynamite": ("다이너마이트!", "BOOM!")}
        self.rings.append({"x": x, "y": y, "t": 0.0, "dur": 0.6, "color": colors[kind]})
        self.add_float(x, y - 40, labels[kind][0] if self.kor else labels[kind][1], colors[kind])
        self.audio.play("misc")
        if kind == "life":
            self.lives += 1
        elif kind == "speed":
            self.boost = BOOST_TIME
            self.audio.play("speed")
        else:
            self.use_dynamite(x, y)

    def use_dynamite(self, ox, oy):
        left, right = self.mx, self.mx + DYNAMITE_RANGE
        for o in self.obstacles[:]:
            if o.rect.right > left and o.rect.left < right:
                self.obstacles.remove(o)
                self.add_explosion(o.rect.centerx, o.rect.centery, 55)
        for m in self.minerals[:]:
            if m.rect.right > left and m.rect.left < right:
                self.minerals.remove(m)
                self.add_explosion(m.rect.centerx, m.rect.centery, 55)
        for f in self.falling[:]:
            if left < f.x < right and f.state != "fall":
                self.falling.remove(f)
        for b in self.boulders[:]:
            if left < b.x < right + 400:
                self.boulders.remove(b)
                self.add_explosion(b.x, GROUND_Y - 30, 55)
        self.add_explosion(ox, oy, 90)
        self.set_shake(0.6, 11)
        self.audio.play("boom")

    # ------------------------------------------------------------------
    #  효과
    # ------------------------------------------------------------------
    def set_shake(self, dur, mag):
        if self.shake_t <= 0 or mag >= self.shake_mag * (self.shake_t / max(self.shake_dur, 1e-6)):
            self.shake_t = self.shake_dur = max(dur, 0.01)
            self.shake_mag = mag

    def add_banner(self, text, dur, color):
        self.banners.append({"text": text, "t": 0.0, "dur": dur, "color": color})

    def add_float(self, x, y, text, color):
        self.floats.append({"x": x, "y": y, "t": 0.0, "text": text, "color": color})

    def ceiling_dust(self, n):
        for _ in range(n):
            self.particles.append(Particle(self.cam_x + random.uniform(0, WIDTH), CEIL_H + random.uniform(0, 12),
                                           random.uniform(-20, 20), 0, random.uniform(0.5, 0.9),
                                           random.choice([(90, 80, 75), (60, 52, 48), (120, 110, 100)]),
                                           random.randint(3, 6), grav=1400))

    def burst(self, x, y, cols, n, up=380):
        for _ in range(n):
            self.particles.append(Particle(x + random.uniform(-14, 14), y + random.uniform(-14, 14),
                                           random.uniform(-100, 260), random.uniform(-up, -60),
                                           random.uniform(0.5, 0.9), random.choice(cols), random.randint(3, 7)))

    def add_explosion(self, x, y, r):
        self.explosions.append({"x": x, "y": y, "t": 0.0, "dur": 0.5, "r": r})
        for _ in range(18):
            ang, sp = random.uniform(0, 6.283), random.uniform(100, 380)
            self.particles.append(Particle(x, y, math.cos(ang) * sp, math.sin(ang) * sp - 80, random.uniform(0.4, 0.8),
                                           random.choice([(255, 170, 40), (255, 220, 80), (230, 90, 30), (90, 80, 70)]),
                                           random.randint(3, 8), grav=500))

    def update_visuals(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for lst, key in ((self.explosions, "dur"), (self.rings, "dur")):
            for e in lst:
                e["t"] += dt
            lst[:] = [e for e in lst if e["t"] < e[key]]
        for pu in self.popups:
            pu["t"] += dt
        self.popups = [pu for pu in self.popups if pu["t"] < POPUP_TIME]
        for f in self.floats:
            f["t"] += dt
        self.floats = [f for f in self.floats if f["t"] < 1.0]
        for b in self.banners:
            b["t"] += dt
        self.banners = [b for b in self.banners if b["t"] < b["dur"]]
        if self.shake_t > 0:
            self.shake_t -= dt
        for ln in self.speed_lines:
            ln[0] -= ln[3] * dt
            if ln[0] < -ln[2]:
                ln[0], ln[1] = WIDTH + random.uniform(0, 200), random.uniform(CEIL_H + 10, GROUND_Y - 10)

        # 존재하는 색조 / 용암 빛 부드럽게 변화
        target = ZONES[self.zone][3]
        for k in range(3):
            self.tint[k] += (target[k] - self.tint[k]) * min(1.0, 1.5 * dt)
        want = 0.22 if self.zone >= 3 else 0.0
        if self.state != "countdown" and self.near_lava():
            want = 1.0
        self.lava_glow += (want - self.lava_glow) * min(1.0, 3 * dt)
        if self.lava_glow > 0.1:      # 용암 불씨
            cam = self.cam_x
            for c in range(int(cam // TILE), int((cam + WIDTH) // TILE) + 1):
                if self.kind_of(c) in ("lava", "plat") and random.random() < 0.05:
                    self.particles.append(Particle(c * TILE + random.uniform(0, TILE), LAVA_Y, random.uniform(-20, 20),
                                                   random.uniform(-160, -60), random.uniform(0.6, 1.2),
                                                   random.choice([(255, 150, 30), (255, 90, 20), (255, 210, 80)]),
                                                   random.randint(2, 4), grav=-20))

    # ------------------------------------------------------------------
    #  그리기
    # ------------------------------------------------------------------
    def tile_blit(self, surf, offset):
        w = surf.get_width()
        x = -int(offset % w)
        while x < WIDTH:
            self.canvas.blit(surf, (x, 0))
            x += w

    def plat_img(self, cols):
        if cols not in self.plat_cache:
            raw = self.A.plat_raw
            w = cols * TILE
            self.plat_cache[cols] = scale_to(raw, w, min(110, w * raw.get_height() / raw.get_width()))
        return self.plat_cache[cols]

    def draw(self):
        c = self.canvas
        cam = int(self.cam_x)
        self.tile_blit(self.far_bg, cam * 0.2)
        if self.near_bg:
            self.tile_blit(self.near_bg, cam * 0.55)
        first = cam // TILE - 1
        last = first + WIDTH // TILE + 3

        for col in range(first, last + 1):             # 천장 + 종유석 장식
            x = col * TILE - cam
            c.blit(self.ceil_tiles[col % len(self.ceil_tiles)], (x, 0))
            ln = 14 + (col * 53) % 38
            off = (col * 7) % 9 - 4
            pygame.draw.polygon(c, (58, 46, 40), [(x + 6, CEIL_H - 1), (x + TILE - 6, CEIL_H - 1), (x + TILE // 2 + off, CEIL_H + ln)])

        for col in range(first, last + 1):             # 땅 / 낭떠러지 / 용암
            x = col * TILE - cam
            k = self.kind_of(col)
            if col >= len(self.ckind):
                continue
            if k == "ground":
                c.blit(self.ground_tiles[col % len(self.ground_tiles)], (x, GROUND_Y))
            elif k == "pit":
                pygame.draw.rect(c, (8, 6, 6), (x, GROUND_Y, TILE, HEIGHT - GROUND_Y))
                pygame.draw.rect(c, (24, 18, 14), (x, GROUND_Y, TILE, 6))
            else:                                       # lava / plat
                pygame.draw.rect(c, (30, 12, 8), (x, GROUND_Y, TILE, LAVA_Y - GROUND_Y))
                off = int(self.time * 40) % TILE
                clip = c.get_clip()
                c.set_clip(pygame.Rect(x, LAVA_Y, TILE, HEIGHT - LAVA_Y))
                c.blit(self.lava_tile, (x - off, LAVA_Y))
                c.blit(self.lava_tile, (x - off + TILE, LAVA_Y))
                c.set_clip(clip)
        col = first                                     # 발판(연속 칸 묶어서)
        while col <= last:
            if self.kind_of(col) == "plat" and col < len(self.ckind):
                e = col
                while self.kind_of(e + 1) == "plat":
                    e += 1
                img = self.plat_img(e - col + 1)
                c.blit(img, (col * TILE - cam, GROUND_Y - 6))
                col = e + 1
            else:
                col += 1

        for m in self.minerals:                         # 광물 / 구조물
            r = m.rect
            if r.right < cam or r.left > cam + WIDTH:
                continue
            x, y = r.left - cam, r.top
            c.blit(self.A.wreck if m.kind == "wreck" else self.A.minerals[m.kind], (x, y))
            if m.hits > 0 and m.hp > 1:
                n = max(2, int(len(m.cracks) * m.hits / m.hp + 0.5))
                for pts in m.cracks[:n]:
                    pygame.draw.lines(c, (25, 18, 12), False, [(x + px, y + py) for px, py in pts], 2)

        for f in self.falling:                          # 낙하 경고 그림자
            if f.state == "warn":
                p = min(1.0, f.t / f.warn)
                w, h = int(30 + 70 * p), int(8 + 8 * p)
                sh = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(sh, (0, 0, 0, int(90 + 110 * p)), sh.get_rect())
                c.blit(sh, (f.x - cam - w // 2, GROUND_Y - h // 2 + 6))
                if int(self.time * 10) % 2 == 0:
                    pygame.draw.ellipse(c, (235, 50, 35), (f.x - cam - w // 2 - 3, GROUND_Y - h // 2 + 3, w + 6, h + 6), 2)

        for o in self.obstacles:
            if o.rect.right < cam or o.rect.left > cam + WIDTH:
                continue
            if o.ttl is not None and o.ttl < 1.0 and int(self.time * 16) % 2 == 0:
                continue
            c.blit(o.img, (o.rect.left - cam, o.rect.top))

        for f in self.falling:
            if f.state == "fall":
                c.blit(f.img, f.img.get_rect(midbottom=(f.x - cam, int(f.bottom))))

        for b in self.boulders:
            img = pygame.transform.rotate(self.A.boulder, b.angle)
            c.blit(img, img.get_rect(center=(b.x - cam, GROUND_Y - 34)))

        self.draw_mole(cam)
        self.draw_miner(cam)

        for pu in self.popups:
            img = self.A.items[pu["kind"]]
            p = pu["t"] / POPUP_TIME
            img.set_alpha(int(255 * (1 - p * p)))
            c.blit(img, img.get_rect(center=(pu["x"] - cam, pu["y"] - 40 * p - 10)))
            img.set_alpha(255)

        for p in self.particles:
            s = max(1, int(p.size * (p.life / p.max_life)))
            pygame.draw.rect(c, p.color, (int(p.x - cam), int(p.y), s, s))

        for e in self.explosions:
            pr = e["t"] / e["dur"]
            R = int(e["r"] * (0.4 + 0.8 * pr))
            img = pygame.transform.scale(self.A.explosion, (2 * R, 2 * R))
            img.set_alpha(int(255 * (1 - pr)))
            c.blit(img, (e["x"] - cam - R, e["y"] - R))
        for r in self.rings:
            pr = r["t"] / r["dur"]
            pygame.draw.circle(c, r["color"], (int(r["x"] - cam), int(r["y"])), int(20 + 70 * pr), max(1, int(5 * (1 - pr))))

        # [신규] 구간 색조 / 용암 빛 / 열기
        t = self.tint
        if t[0] < 254 or t[1] < 254 or t[2] < 254:
            c.fill((int(t[0]), int(t[1]), int(t[2])), special_flags=pygame.BLEND_RGB_MULT)
        g = self.lava_glow
        if g > 0.02:
            c.fill((int(80 * g), int(30 * g), 0), special_flags=pygame.BLEND_RGB_ADD)
            self.heat_haze(c, g)
        self.vignette.set_alpha(min(255, 200 + 18 * self.zone))
        c.blit(self.vignette, (0, 0))

        ox = oy = 0
        if self.shake_t > 0:
            mag = max(1, int(self.shake_mag * self.shake_t / self.shake_dur))
            ox, oy = random.randint(-mag, mag), random.randint(-mag, mag)
        self.screen.fill((0, 0, 0))
        self.screen.blit(c, (ox, oy))
        if self.state == "menu":
            self.draw_menu()
            return
        self.draw_screen_fx()
        self.draw_hud()

    def heat_haze(self, c, g):
        """[신규] 용암 열기: 바닥 근처 가로줄을 사인파로 흔든다."""
        y0, hgt = GROUND_Y - 150, 190
        src = c.subsurface((0, y0, WIDTH, hgt)).copy()
        amp = 2.0 * g
        for y in range(0, hgt, 2):
            dx = int(math.sin(self.time * 4 + y * 0.11) * amp)
            if dx:
                c.blit(src, (dx, y0 + y), (0, y, WIDTH, 2))

    def draw_mole(self, cam):
        img = self.A.mole2 if self.chase_stage >= MOLE2_FROM_STAGE else self.A.mole1
        bob = int(math.sin(self.mole_bob * 14) * 3) if self.state != "gameover" else 0
        x = int(self.mole_x - cam)
        if -150 < x < WIDTH + 150:
            self.canvas.blit(img, img.get_rect(midbottom=(x, GROUND_Y + 6 + bob)))

    def draw_miner(self, cam):
        hb = pygame.Rect(int(self.mx - cam), int(self.my), HB_W, HB_H)
        if self.boosting and self.state == "play":
            fx = self.A.speed_fx
            fx.set_alpha(150 + int(80 * math.sin(self.time * 30)))
            self.canvas.blit(fx, fx.get_rect(midright=(hb.left + 10, hb.centery)))
            fx.set_alpha(255)
        if self.state == "gameover":
            img = self.A.miner_dead
        elif self.invincible > 0 and int(self.time * 14) % 2 == 0:
            return
        elif self.state in ("countdown", "menu"):
            img = self.A.miner_idle
        elif self.pick_t >= 0:
            img = self.A.miner_pick[min(2, int(self.pick_t / PICK_FRAME_TIME))]
        elif not self.on_ground:
            img = self.A.miner_jump[min(4, int(self.jump_t / JUMP_ANIM_TIME * 5))]
        elif self.boosting:
            img = self.A.miner_speed[int(self.anim_t / (RUN_FRAME_TIME * 0.7)) % 2]
        else:
            img = self.A.miner_run[int(self.anim_t / RUN_FRAME_TIME) % 4]
        self.canvas.blit(img, img.get_rect(midbottom=(hb.centerx, hb.bottom + 2)))

    def draw_screen_fx(self):
        """[신규] 화면 가장자리 경고 / 속도감 / 붕괴 경고."""
        s = self.screen
        edge = max(self.warn_level, 0.5 if self.cavein.state == "omen" else 0.0)
        if self.state == "play" and edge > 0.02:
            pulse = 0.65 + 0.35 * math.sin(self.time * 12)
            self.edge_red.set_alpha(int(255 * min(1.0, edge) * pulse * 0.75))
            s.blit(self.edge_red, (0, 0))
        if self.boosting and self.state == "play":
            for x, y, ln, _sp in self.speed_lines:
                pygame.draw.line(s, (225, 245, 255), (x, y), (x + ln, y), 2)
        if self.boulder_warn > 0 or (self.boulders and self.boulders[0].x > self.cam_x + WIDTH):
            if int(self.time * 10) % 2 == 0:
                pygame.draw.polygon(s, (240, 50, 40), [(WIDTH - 20, GROUND_Y - 50), (WIDTH - 62, GROUND_Y - 30), (WIDTH - 20, GROUND_Y - 10)])
                self.text(self.f_mid, "!", (WIDTH - 82, GROUND_Y - 46), (255, 230, 120))

    def text(self, font, s, pos, color=(255, 255, 255), center=False, outline=(0, 0, 0), alpha=255):
        img = font.render(s, True, color)
        o = font.render(s, True, outline)
        if alpha < 255:
            img.set_alpha(alpha)
            o.set_alpha(alpha)
        r = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            self.screen.blit(o, r.move(dx, dy))
        self.screen.blit(img, r)

    def draw_menu(self):
        """[신규] 시작 화면: 제목 + 돌 버튼."""
        s = self.screen
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        s.blit(shade, (0, 0))
        self.text(self.f_title, "광부 vs 두더지" if self.kor else "MINER vs MOLE", (WIDTH // 2, 100), (255, 214, 110), center=True)
        self.text(self.f_mid, "동굴 탈출" if self.kor else "CAVE ESCAPE", (WIDTH // 2, 175), (230, 210, 180), center=True)
        mx, my = pygame.mouse.get_pos()
        hover = self.btn_rect.collidepoint(mx, my)
        mood = 2 if hover and pygame.mouse.get_pressed()[0] else (1 if hover else 0)
        r = self.btn_rect.move(0, 3 if mood == 2 else 0)
        sh = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 110), sh.get_rect(), border_radius=16)
        s.blit(sh, (r.x + 5, r.y + 8))
        s.blit(self.btn_imgs[mood], r)
        label = "게임 시작" if self.kor else "START"
        txt = self.f_mid.render(label, True, (235, 232, 225))
        dark = self.f_mid.render(label, True, (38, 36, 40))
        tr = txt.get_rect(center=r.center)
        s.blit(dark, tr.move(2, 3))
        s.blit(txt, tr)
        hint = "Enter / Space 로도 시작" if self.kor else "or press Enter / Space"
        self.text(self.f_tiny, hint, (WIDTH // 2, self.btn_rect.bottom + 34), (210, 200, 185), center=True)

    def draw_hud(self):
        s = self.screen
        for i in range(self.lives):
            s.blit(self.A.heart, (14 + (i % 10) * 34, 12 + (i // 10) * 34))
        self.text(self.f_small, f"{int(self.meters)} m", (WIDTH - 150, 14))
        self.text(self.f_tiny, (f"점수 {self.score}" if self.kor else f"SCORE {self.score}"), (WIDTH - 150, 44))
        zname = ZONES[self.zone][1] if self.kor else ZONES[self.zone][2]
        self.text(self.f_tiny, zname, (WIDTH - 150, 66), (255, 220, 140))
        if self.boost > 0 and self.state == "play":
            pygame.draw.rect(s, (20, 20, 20), (14, 76, 160, 12))
            pygame.draw.rect(s, (90, 210, 255), (14, 76, int(160 * self.boost / BOOST_TIME), 12))
            pygame.draw.rect(s, (255, 255, 255), (14, 76, 160, 12), 1)

        # [신규] 두더지 추격 게이지 (실제 거리 반영)
        gx, gy, gw, gh = WIDTH // 2 - 150, 16, 300, 16
        d = self.chase_danger()
        pygame.draw.rect(s, (25, 20, 18), (gx, gy, gw, gh))
        col = (int(60 + 195 * min(1, d * 2)), int(220 - 170 * max(0, d - 0.4) / 0.6), 40)
        pygame.draw.rect(s, col, (gx, gy, int(gw * d), gh))
        pygame.draw.rect(s, (255, 255, 255) if d < 0.75 or int(self.time * 8) % 2 else (255, 60, 50), (gx, gy, gw, gh), 2)
        s.blit(fit(self.A.mole2 if self.chase_stage >= 1 else self.A.mole1, 40, 28), (gx + gw + 8, gy - 8))
        self.text(self.f_tiny, (f"추격 {self.chase_stage + 1}단계" if self.kor else f"CHASE LV{self.chase_stage + 1}"),
                  (WIDTH // 2, gy + 30), (255, 200, 160), center=True)

        for f in self.floats:
            self.text(self.f_small, f["text"], (f["x"] - self.cam_x, f["y"] - 40 * f["t"]), f["color"], center=True,
                      alpha=int(255 * (1 - f["t"])))
        for i, b in enumerate(self.banners):
            p = b["t"] / b["dur"]
            a = int(255 * min(1.0, 4 * p, 4 * (1 - p)))
            self.text(self.f_banner, b["text"], (WIDTH // 2, 120 + i * 60), b["color"], center=True, alpha=max(0, a))

        if self.state == "countdown":
            n = 3 - int(self.count_t)
            self.text(self.f_big, str(max(1, n)), (WIDTH // 2, HEIGHT // 2 - 30), (255, 220, 90), center=True)
            hint = "스페이스바: 점프 / 마우스 왼쪽: 곡괭이" if self.kor else "SPACE: jump / LEFT CLICK: pickaxe"
            self.text(self.f_small, hint, (WIDTH // 2, HEIGHT - 40), center=True)
        elif self.go_t > 0:
            self.text(self.f_big, "GO!", (WIDTH // 2, HEIGHT // 2 - 30), (120, 255, 140), center=True)

        if self.state == "gameover":
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 140))
            s.blit(shade, (0, 0))
            self.text(self.f_title, "게임 오버" if self.kor else "GAME OVER", (WIDTH // 2, HEIGHT // 2 - 60), (255, 80, 70), center=True)
            self.text(self.f_mid, (f"이동 거리 {int(self.meters)} m   점수 {self.score}" if self.kor
                                   else f"Distance {int(self.meters)} m   Score {self.score}"),
                      (WIDTH // 2, HEIGHT // 2 + 15), center=True)
            self.text(self.f_small, (f"최고 점수 {self.best}" if self.kor else f"BEST {self.best}"), (WIDTH // 2, HEIGHT // 2 + 60), (255, 220, 140), center=True)
            self.text(self.f_small, "R 키: 다시 시작   ESC: 종료" if self.kor else "R: restart   ESC: quit",
                      (WIDTH // 2, HEIGHT // 2 + 100), center=True)

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                self.handle_event(e)
            self.update(dt)
            self.draw()
            pygame.display.flip()


MINER_STONE = MINERAL_COLORS["stone"]


def main():
    pygame.init()
    try:
        pygame.mixer.init()
    except pygame.error:
        print("[알림] 오디오 장치를 초기화하지 못해 소리 없이 실행합니다.")
    pygame.display.set_caption("광부 vs 두더지 - 동굴 탈출")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    Game(screen).run()


if __name__ == "__main__":
    main()