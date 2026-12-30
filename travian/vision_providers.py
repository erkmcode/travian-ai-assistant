"""Yerel OCR ve yorumlama sınırları. Sağlayıcı değerleri daima taslaktır."""
from dataclasses import dataclass
from typing import Protocol
from .capture import recognize
from .spatial import match


class OCRProvider(Protocol):
    external: bool

    def recognize(self, handle, owner, **options) -> dict: ...


class Interpreter(Protocol):
    external: bool

    def classify(self, data: dict): ...
    def interpret(self, data: dict, marks: dict) -> tuple[dict,set,list]: ...


class WindowsOCR:
    external = False
    recognize = staticmethod(recognize)


class LocalInterpreter:
    external = False

    def classify(self, data):
        from .frames import identify
        return identify(data["lines"], data.get("regions"))

    def interpret(self, data, marks):
        from .regional import analyze, is_resources
        if is_resources(data.get("regions")):
            values,bad,notes = analyze(data).draft()
            if marks:
                notes.append("Bölgesel okumada düzeltme için değer tablosunu kullanın.")
            return values,bad,notes
        from .frames import Page
        if self.classify(data)==Page.VILLAGE_CENTER:
            from .center import review, SLOT
            from .vision import clean, parse
            if (data.get("regions") or {}).get("center"):
                reading = analyze(data)
                values,bad,notes = reading.draft()
                return values,bad,review(data)+notes
            lines = [s for s in data["lines"] if not SLOT.fullmatch(clean(s))]
            values,bad = parse(lines)
            return values,bad,review(data)
        return match(data,marks)


@dataclass(frozen=True)
class Providers:
    ocr: OCRProvider = WindowsOCR()
    interpreter: Interpreter = LocalInterpreter()

    def check(self):
        if any(getattr(p,"external",True) is not False for p in (self.ocr,self.interpreter)):
            raise ValueError("Harici görüntü aktarımı kapalı.")

    def analyze(self, data, marks):
        self.check()
        from .frames import permitted, identify, Page
        page = self.interpreter.classify(data)
        if not isinstance(page,Page) or page != identify(data["lines"], data.get("regions")):
            page = Page.UNKNOWN
        values,bad,notes = self.interpreter.interpret(data,marks)
        if page == Page.UNKNOWN:
            notes = [*notes, "Ekran düzeni doğrulanamadı. Tam pencereyi ve tarayıcı yakınlaştırmasını kontrol edin."]
        from .vision import validate, PAGES
        parsed = {}
        rejected = set(bad)
        for k,x in values.items():
            if k not in PAGES or not permitted(page,k) or k in rejected:
                continue
            try:
                parsed[k] = validate(k,str(x))
            except ValueError:
                rejected.add(k)
        return page, parsed, {k for k in rejected if permitted(page,k)}, list(notes)
