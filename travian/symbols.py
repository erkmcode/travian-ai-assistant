"""Aynı oturumda tanıtılan simgeleri sayı kutusuna göre ölçekleyerek karşılaştır."""
from dataclasses import dataclass



def color_distance(a,b):
    if not a or len(a)!=len(b):
        return 255
    return sum(abs(x-y) for x,y in zip(a,b))/len(a)


def sample(image, rect):
    left, top, width, height = rect
    if left < 0 or top < 0 or left+width > image.width() or top+height > image.height():
        return ()
    return tuple(channel for y in range(8) for x in range(8)
                 for channel in image.get(int(left+(x+.5)*width/8), int(top+(y+.5)*height/8)))


@dataclass(frozen=True)
class Symbol:
    key: object
    rect: tuple
    colors: tuple

    @classmethod
    def learn(cls, key, image, box, rect):
        x,y,w,h = rect
        if min(w,h)<5 or max(w,h)>6*box.h:
            raise ValueError("Yalnız simgeyi kapsayan küçük bir dikdörtgen çizin.")
        if x < box.x+box.w and box.x < x+w and y < box.y+box.h and box.y < y+h:
            raise ValueError("Simge örneğine sayı girmemeli.")
        colors = sample(image,rect)
        if not colors or max(max(colors[i::3])-min(colors[i::3]) for i in range(3)) < 40:
            raise ValueError("Simge yeterince ayırt edilemiyor.")
        relative = ((x-box.x)/box.h,(y-box.mid[1])/box.h,w/box.h,h/box.h)
        if max(abs(relative[0]),abs(relative[1]))>12:
            raise ValueError("Seviye veya miktara yakın bir simge seçin.")
        return cls(key, relative, colors)

    def score(self, image, box):
        dx,dy,w,h = self.rect
        s = box.h
        colors = sample(image,(box.x+dx*s,box.mid[1]+dy*s,w*s,h*s))
        if not colors:
            return 255
        return color_distance(self.colors,colors)


def restore_profile(rows):
    result = {}
    for row in rows:
        key = tuple(row["key"]) if isinstance(row["key"],list) else row["key"]
        result[key] = Symbol(key,tuple(row["rect"]),tuple(row["colors"]))
    return result


def classify(image, numbers, templates):
    matches = {}
    uncertain = set()
    for box in numbers:
        scores = {}
        for symbol in templates.values():
            if isinstance(symbol.key,tuple) and symbol.key[0]=="building":
                continue
            score = symbol.score(image,box)
            scores[symbol.key] = min(scores.get(symbol.key,255),score)
        ranked = sorted(scores.items(),key=lambda item:item[1])
        if not ranked or ranked[0][1]>15:
            continue
        if len(ranked)>1 and ranked[1][1]-ranked[0][1]<8:
            uncertain.add(box)
        else:
            matches[box] = ranked[0][0]
    return matches, uncertain
