#!/usr/bin/env python3
"""각 글 하단에 '관련 글 3개' 블록을 넣는다.
- 같은 카테고리에서 최근 글 3개(날짜 내림차순), 글마다 시작점을 돌려 같은 카테고리 글이 같은 목록을 받지 않게 한다
- 카테고리 인원이 3개 미만이면 fallback 카테고리에서 채운다
- 이미 class="related" 블록이 있으면 건드리지 않는다
사용: python3 _tools/add_related.py [--dry]
"""
import glob
import os
import re
import sys

DRY = "--dry" in sys.argv

CATEGORIES = {
    "A": ["homegym-start", "homegym-floor", "floor-noise-mat", "homegym-storage", "dumbbell",
          "powerrack", "pullup", "pushup-bar", "kettlebell", "lifting-strap-belt", "gym-ball",
          "indoor-bike", "treadmill", "stepper-trampoline", "home-workout-gear", "indoor-shoes",
          "knee-wrist-support", "fitness-gift"],
    "B": ["yoga-mat", "foam-roller", "stretching-band", "grip-strengthener", "massage-gun",
          "home-workout-clothes", "january-diet-gear", "lunar-new-year-home-workout"],
    "C": ["protein", "chicken-breast", "konjac-salad"],
    "D": ["air-fryer", "airfryer-liner", "electric-kettle", "capsule-coffee-machine",
          "party-pot-grill", "kitchen-consumables", "kitchen-shelf", "food-container",
          "kimchi-container", "mealprep-container", "lunch-box", "tumbler", "kitchen-scale",
          "wine-opener"],
    "E": ["drawer-organizer", "compression-bag", "drying-rack", "laundry-detergent", "indoor-slipper"],
    "F": ["humidifier", "humidifier-care", "steam-humidifier", "mini-humidifier", "dehumidifier",
          "heater", "air-purifier", "electric-blanket-13", "electric-blanket-care",
          "electric-blanket-14", "water-heating-mat", "microfiber-blanket", "knee-heater", "shoe-dryer"],
    "G": ["mop", "vacuum-filter", "robot-vacuum-parts", "air-duster", "car-vacuum", "shower-filter"],
    "H": ["dog-pee-pad", "dog-bed-stairs", "dog-winter-coat", "cat-litter"],
    "I": ["camping-lantern", "camp-heater", "winter-hiking-gear", "fishing-winter-gear",
          "golf-winter-gear", "winter-running", "car-frost", "men-winter-thermal"],
    "J": ["power-bank", "wireless-charger", "smartwatch", "wireless-keyboard-mouse",
          "monitor-stand", "car-charger", "laptop-stand"],
    "K": ["eye-massager", "foot-massager", "hair-styler", "blood-pressure-monitor", "hand-cream"],
    "L": ["baby-bathtub", "baby-thermal-underwear", "play-mat"],
}
FALLBACK = {
    "A": ["B", "F"], "B": ["A"], "C": ["B", "A"], "D": ["E", "F"], "E": ["D", "G"],
    "F": ["E", "K"], "G": ["F", "D"], "H": ["L", "E"], "I": ["F", "G"], "J": ["K", "D"],
    "K": ["J", "F"], "L": ["E", "H"],
}
# 사이트 주제상 가장 쓸모 있는 조합은 직접 지정
HAND_PICKED = {
    "food-container": ["kimchi-container", "mealprep-container", "airfryer-liner"],
    "dog-pee-pad": ["dog-bed-stairs", "dog-winter-coat", "cat-litter"],
    "air-duster": ["car-vacuum", "vacuum-filter", "robot-vacuum-parts"],
    "protein": ["chicken-breast", "konjac-salad", "january-diet-gear"],
    "chicken-breast": ["protein", "konjac-salad", "january-diet-gear"],
    "konjac-salad": ["protein", "chicken-breast", "january-diet-gear"],
    "baby-bathtub": ["baby-thermal-underwear", "play-mat", "indoor-slipper"],
    "baby-thermal-underwear": ["baby-bathtub", "play-mat", "indoor-slipper"],
    "play-mat": ["floor-noise-mat", "baby-bathtub", "baby-thermal-underwear"],
    "cat-litter": ["dog-pee-pad", "dog-bed-stairs", "dog-winter-coat"],
    "dog-bed-stairs": ["dog-pee-pad", "dog-winter-coat", "cat-litter"],
    "dog-winter-coat": ["dog-pee-pad", "dog-bed-stairs", "cat-litter"],
    "men-winter-thermal": ["winter-running", "winter-hiking-gear", "baby-thermal-underwear"],
    "laptop-stand": ["monitor-stand", "wireless-keyboard-mouse", "wireless-charger"],
    "wine-opener": ["party-pot-grill", "capsule-coffee-machine", "food-container"],
}


def key_of(path):
    stem = os.path.basename(path)[:-5]
    if stem.endswith("electric-blanket"):
        return "electric-blanket-13" if "12-13" in stem else "electric-blanket-14"
    return stem[11:]


def title_of(text):
    m = re.search(r"<h1>(.*?)</h1>", text, re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""


def main():
    files = sorted(glob.glob("posts/*.html"))
    keymap = {key_of(f): f for f in files}
    cat_of = {k: c for c, ks in CATEGORIES.items() for k in ks}
    unmapped = [key_of(f) for f in files if key_of(f) not in cat_of]
    if unmapped:
        print("!! 카테고리 미지정:", unmapped)
        return 1
    if len(keymap) != len(files):
        print("!! 키 충돌")
        return 1

    titles = {k: title_of(open(keymap[k], encoding="utf-8").read()) for k in keymap}
    # 최근 날짜 먼저, 같은 날짜는 파일명 순
    by_recency = sorted(keymap, key=lambda k: os.path.basename(keymap[k]))
    by_recency.sort(key=lambda k: os.path.basename(keymap[k])[:10], reverse=True)

    def recent(keys):
        return [k for k in by_recency if k in keys]

    added = skipped = 0
    for k in by_recency:
        path = keymap[k]
        text = open(path, encoding="utf-8").read()
        # 이미 넣은 블록은 지우고 다시 계산한다(재실행 가능하게)
        if 'class="related"' in text:
            text = re.sub(r'  <nav class="related".*?</nav>\n', "", text, flags=re.S)
            skipped += 1
        body = text.split('</article>')[0]
        already = {h for h in re.findall(r'href="([^"]+\.html)"', body) if '/' not in h}
        cat = cat_of[k]
        if k in HAND_PICKED:
            picks = HAND_PICKED[k]
        else:
            picks = []
            for c in [cat] + FALLBACK.get(cat, []):
                cand = recent([x for x in CATEGORIES[c]
                               if x != k and x not in picks
                               and os.path.basename(keymap[x]) not in already])
                if not cand:  # 본문에 이미 링크된 글밖에 없으면 중복을 허용한다
                    cand = recent([x for x in CATEGORIES[c] if x != k and x not in picks])
                if not cand:
                    continue
                # 같은 카테고리 글이 모두 같은 목록을 받지 않도록 시작점을 돌린다
                start = CATEGORIES[c].index(k) % len(cand) if k in CATEGORIES[c] else 0
                rotated = cand[start:] + cand[:start]
                picks += rotated[: 3 - len(picks)]
        if len(picks) != 3:
            print("!! 관련 글 부족:", k, picks)
            return 1
        items = "\n".join('    <li><a href="%s">%s</a></li>'
                          % (os.path.basename(keymap[p]), titles[p]) for p in picks)
        block = ('  <nav class="related" aria-label="관련 글">\n'
                 '  <h2>관련 글</h2>\n'
                 '  <ul>\n%s\n  </ul>\n'
                 '  </nav>\n' % items)
        if "</article>" not in text:
            print("!! </article> 없음:", path)
            return 1
        if not DRY:
            open(path, "w", encoding="utf-8").write(text.replace("</article>", block + "</article>", 1))
        added += 1
    print("added:", added, "skipped:", skipped, "total:", len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
