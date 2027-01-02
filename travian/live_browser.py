"""International 31 İncelemeA hesabı için sınırlı canlı tarayıcı oturumu."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import re
from threading import Event
from unicodedata import category
from urllib.parse import parse_qs, urlsplit

from .catalog import BUILDINGS, BY_ID, KNOW, level as catalog_level, upgrade
from .center import NAMES
from .executor import NotWritten, SecurityStop
from .game_observation import GameDraft, SafetyStop, check_security, construction, plots
from .operations import OperationKind as Kind
from .schema import FIELDS, RES
from .simulator import crop_needed
from .validation import check_level
from .vision import UNIT_ALIASES, clean


@dataclass(frozen=True)
class LiveProfile:
    account: tuple[str, str]
    origin: str
    test_hours: int | None = None

    @property
    def label(self):
        return " / ".join(self.account)


PROFILE_A = LiveProfile(("International 31", "İncelemeA"), "https://profile-a.example.invalid")
PROFILE_B = LiveProfile(("Arabics 31", "İncelemeB"), "https://profile-b.example.invalid", 10)
LIVE_PROFILES = (PROFILE_A, PROFILE_B)
ORIGIN, ACCOUNT = PROFILE_A.origin, PROFILE_A.account
KINDS = {Kind.FIELD_UPGRADE, Kind.BUILDING_UPGRADE, Kind.TRAIN}
FIELD_IDS = dict(enumerate(FIELDS, 1))
PAGE_PATHS = ("/resources", "/village", "/building")
TIMEOUT = 4500
QUEUE_NAMES = {clean(label): key for key, details in BUILDINGS.items() for label in (key, details["tr"], details["en"])} | NAMES

# Tüm kanıt tek değerlendirmeden alınır. Form değerleri, çerezler ve oturum
# belirteçleri okunmaz. Adres kanıtı yalnız görünür sayfanın rotasıdır.
SCREEN = r"""(_html, scope) => {
    const origin = location.origin;
    const path = location.pathname;
    if (origin !== scope.origin || !scope.paths.includes(path)) return null;
    const visible = e => e.getClientRects().length && getComputedStyle(e).visibility === 'visible';
    const nodes = (root, query) => [...root.querySelectorAll(query)].filter(visible);
    const text = e => e?.innerText?.trim() || '';
    const clean = s => s.replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g, '').trim();
    const box = nodes(document, '#villageBoxes');
    const nav = box.length === 1 ? box[0] : null;
    const fields = nav ? nodes(nav, 'input[type=text],input:not([type])') : [];
    const active = fields.length === 1 ? clean(fields[0].value) : '';
    const links = nav ? nodes(nav, 'a[href]').filter(e => {
        const u = new URL(e.href, location.href);
        return u.origin === origin && scope.paths.includes(u.pathname) && clean(text(e));
    }) : [];
    const coords = /^\(\s*[−-]?\d{1,3}\s*\|\s*[−-]?\d{1,3}\s*\)$/;
    const coordFor = link => {
        for (let p=link.parentElement; p && p!==nav; p=p.parentElement) {
            const other = links.filter(e=>p.contains(e));
            if (other.length!==1) break;
            const found=clean(text(p)).split('\n').map(s=>s.trim()).find(s=>coords.test(s));
            if (found) return found;
            const inline=clean(text(p)).match(/\(\s*[−-]?\d{1,3}\s*\|\s*[−-]?\d{1,3}\s*\)/g);
            if (inline?.length===1) return inline[0];
        }
        return null;
    };
    const only = (query, root=document) => {
        const found = nodes(root,query);
        return found.length===1 ? text(found[0]) : null;
    };
    const resources = ['lumber','clay','iron','crop','balance'];
    const stockLinks = resources.map(k=>nodes(document,'a[href*="/production?t='+k+'"]'));
    const capacities = [only('#stockBarWarehouse'), only('#stockBarGranary')];
    const bar = document.querySelector('#stockBar');
    if (bar && capacities.some(value=>!value) && stockLinks.every(items=>items.length===1 && bar.contains(items[0]))) {
        const number = e=>/^[−-]?\d+(?:[.\s]\d{3})*$/.test(clean(text(e)));
        const counter = 'span, div, a, b, strong, li';
        const counters = nodes(bar,counter).filter(e=>number(e) && !nodes(e,counter).some(number));
        // Depo, ilk üç stok, ambar, tahıl stoku ve serbest tahıl sırası.
        const positions = [1,2,3,5];
        if (counters.length===7 && positions.every((p,i)=>stockLinks[i][0].contains(counters[p]))
            && stockLinks[4][0].contains(counters[6])
            && [0,4].every(p=>!stockLinks.some(items=>items[0].contains(counters[p])))) {
            capacities[0] ||= text(counters[0]);
            capacities[1] ||= text(counters[4]);
        }
    }
    const slots = nodes(document,'a[href*="inslot="]').map(e=>{
        const u=new URL(e.href, location.href);
        const position = u.searchParams.get('inslot');
        const label = e.getAttribute('aria-label') || e.getAttribute('title') || '';
        const n = label.match(/(?:\bSeviye|\bLevel)\s*:?\s*(\d+)/i)?.[1];
        const explicitZero = path === '/resources' && e.matches('.resourceField.level0')
            && e.classList.contains('buildingSlot' + position);
        return [u.origin,u.pathname,position,u.searchParams.get('id'),text(e) || e.getAttribute('data-level') || n || (explicitZero ? '0' : '')];
    });
    const vacant = path === '/village' ? nodes(document,'a[href*="/slot?id="]').map(e=>{
        const u = new URL(e.href, location.href);
        return u.origin === origin && u.pathname === '/slot' ? u.searchParams.get('id') : null;
    }) : [];
    const rows = id => nodes(document, '#' + id + ' tr').map(e=>nodes(e,'td').map(text));
    const queue = nodes(document,'#buildingList, .buildingList');
    const queueItems = queue.length===1 ? nodes(queue[0],'li') : [];
    const queueSlots = queueItems.map(item=>{
        const links = nodes(item,'a[href*="inslot="]').map(link=>new URL(link.href,location.href))
            .filter(url=>url.origin===origin && url.pathname==='/building');
        return links.length===1 ? links[0].searchParams.get('inslot') : null;
    });
    const queueHeading = text(document.body).split('\n').some(s=>/^(?:İnşaat emri|Construction(?: orders?| queue)?|Building (?:orders?|queue))\s*:/i.test(s.trim()));
    const training = nodes(document,'#trainingQueue, .trainingQueue, table.under_progress');
    return {
        origin, path, title:document.title, language:document.documentElement.lang, active,
        owner:nav && text(nav).split('\n').some(s=>clean(s)===scope.player),
        villages:links.map(e=>[clean(text(e)),coordFor(e)]).filter(([name,xy])=>xy || /^\[[^\[\]]+\]$/.test(name)), sidebar:text(nav),
        stock:stockLinks.slice(0,4).map(items=>items.length===1 ? text(items[0]) : null),
        free:stockLinks[4].length===1 ? text(stockLinks[4][0]) : null,
        caps:capacities, slots, vacant,
        production:rows('production'), troops:rows('troops'),
        queue:queue.length===1 && (queueItems.length || !text(queue[0])) ? queueItems.map(text) : null,
        queueSlots, queueHeading,
        training:training.length===1 ? nodes(training[0],'tr,li').map(text).filter(Boolean) : null,
        heading:only('h1'),
        security:!!document.querySelector('iframe[src*="captcha" i],input[type=password],'
            +'[id*="captcha" i],[class*="captcha" i],[data-security-check],#challenge-form'),
        securityText:nodes(document,'h1,[role=alert]').map(text)
    };
}"""

# Sayfanın normal kontrolüne en yakın tek kaynak grubunu bulur. Birden çok
# teklifi içeren bir üst öğeden fiyat veya eğitim adedi seçilmez.
OFFER = r"""(button, training) => {
    const text=e=>e?.innerText?.trim()||'';
    const visible=e=>e.getClientRects().length && getComputedStyle(e).visibility==='visible';
    const number=s=>/^[\d.\s\u202a-\u202e\u2066-\u2069]+$/.test(s)&&/\d/.test(s);
    const clocks=root=>[...root.querySelectorAll('*')].filter(e=>!e.children.length && visible(e))
        .map(text).filter(s=>/^\d{1,3}:[0-5]\d:[0-5]\d$/.test(s));
    const prices=(root, contract=false)=>[1,2,3,4].map(i=>{
        const selector = contract ? '.inlineIcon.resource > i.r'+i+'Big' : '.r'+i+', [data-resource="r'+i+'"]';
        const matches=[...root.querySelectorAll(selector)].filter(visible);
        if(matches.length!==1) return null;
        let node=matches[0];
        for(let j=0;node && j<3 && node!==root;j++,node=node.parentElement){
            for(const s of [text(node),text(node.nextElementSibling)]) if(number(s)) return s;
        }
        return null;
    });
    if(training){
        const form=button.closest('form');
        if(!form) return null;
        const inputs=[...form.querySelectorAll('input[type=number],input[type=text],input:not([type])')].filter(visible);
        const phalanx=[...form.querySelectorAll('a,span,label,img')].filter(visible)
            .some(e=>[text(e),e.getAttribute('alt'),e.getAttribute('aria-label')]
                .some(value=>/^(?:Phalanx|Falanks)$/i.test(value||'')));
        if(inputs.length!==1 || !inputs[0].name || !phalanx) return null;
        const cost=prices(form);
        const time=clocks(form);
        return cost.every(Boolean)&&time.length===1 ? {cost,time:time[0],input:inputs[0].name} : null;
    }
    const normal = button.closest('.upgradeButtonsContainer > .section1');
    if(normal){
        const upgrade = normal.parentElement.parentElement;
        if(!upgrade.matches('.upgradeBuilding')) return null;
        const contracts = [...upgrade.querySelectorAll(':scope > #contract.contractWrapper > .charges')].filter(visible);
        if(contracts.length!==1) return null;
        const cost = prices(contracts[0], true);
        const time = clocks(normal);
        return cost.every(Boolean)&&time.length===1 ? {cost,time:time[0]} : null;
    }
    for(let p=button.parentElement,n=0;p && n<8;p=p.parentElement,n++){
        if(p===document.body) break;
        const cost=prices(p);
        const time=clocks(p);
        if(cost.every(Boolean)&&time.length===1) return {cost,time:time[0]};
    }
    return null;
}"""


def normalized(text):
    return "".join(ch for ch in text if category(ch) != "Cf").replace("−", "-").strip()


def amount(value, *, signed=False):
    text = normalized(value or "")
    if not re.fullmatch((r"-?" if signed else "") + r"(?:\d+|\d{1,3}(?:[.\s]\d{3})+)", text):
        raise ValueError("Görünür sayı doğrulanamadı.")
    return int(re.sub(r"[.\s]", "", text))


def seconds(text):
    match = re.fullmatch(r"(\d{1,3}):([0-5]\d):([0-5]\d)", normalized(text))
    if not match:
        raise ValueError("Görünür süre doğrulanamadı.")
    hours, minutes, rest = map(int, match.groups())
    return hours*3600 + minutes*60 + rest


def scoped_url(url, origin=ORIGIN):
    parsed = urlsplit(url)
    if f"{parsed.scheme}://{parsed.netloc}" != origin or parsed.path not in PAGE_PATHS:
        raise NotWritten("Tarayıcı izinli oyun ekranında değil.")
    return parsed


def site_rows(sample):
    rows = {}
    for origin, path, position, kind, label in sample["slots"]:
        if origin != sample.get("origin", ORIGIN) or path != "/building" or not position or not position.isdecimal():
            continue
        if not kind or not kind.isdecimal() or not normalized(label).isdecimal():
            continue
        pos, code, level = int(position), int(kind), amount(label)
        name = FIELD_IDS.get(code) if pos <= 18 else BY_ID.get(code)
        if not 1 <= pos <= 40 or not name:
            continue
        check_level(name, level, capital=pos <= 18)
        if pos in rows and rows[pos] != (name, level, code):
            raise ValueError("Bina konumu çelişkili.")
        rows[pos] = name, level, code
    return rows


def queue_rows(sample):
    if sample["queue"] is None:
        return None
    rows = []
    for text in sample["queue"]:
        match = re.search(r"([^\n]+?)\s+(?:Seviye|Level)\s+(\d+)\s*(\d{1,3}:[0-5]\d:[0-5]\d)", normalized(text), re.I)
        if not match:
            raise ValueError("Canlı inşaat kuyruğu okunamadı.")
        name = QUEUE_NAMES.get(clean(match[1]))
        rows.append(dict(kind=name, target=int(match[2]), seconds=seconds(match[3])))
    return construction(rows, capital=True)


def to_draft(sample, stamp, profile=PROFILE_A):
    identity = (*profile.account, sample["active"])
    fields = {"active_village": identity[2], "speed": "3"}
    number_fields = {f"stock{i}": value for i,value in enumerate(sample["stock"])}
    number_fields.update(zip(("capacity", "granary"), sample["caps"], strict=True))
    for key,value in number_fields.items():
        if value:
            fields[key] = str(amount(value))
    if sample.get("free"):
        fields["free"] = str(amount(sample["free"], signed=True))
    visible_names = {clean(name): i for i, pair in enumerate(zip(RES, ("Wood", "Clay", "Iron", "Crop"))) for name in pair}
    visible_names.update({"lumber": 0, "wheat": 3})
    production = {visible_names[clean(cell).strip(":")]: row[-1] for row in sample["production"] for cell in row[:-1]
                  if clean(cell).strip(":") in visible_names}
    for i, value in production.items():
        if value:
            fields[f"net_hourly{i}"] = str(amount(value, signed=True))
    population = re.search(r"(?:Nüfus|Population)\s*:+\s*([\d.]+)", normalized(sample["sidebar"]), re.I)
    if population:
        fields["population"] = str(amount(population[1]))
    roster = []
    for name, raw in sample["villages"]:
        if raw:
            xy = normalized(raw).strip("()").split("|")
            roster.append((name, [amount(n, signed=True) for n in xy]))
    if len(roster) == len(sample["villages"]):
        fields["villages"] = roster
    for row in sample["troops"]:
        if (len(row) == 3 and (not row[0] or clean(row[0]) == clean(row[2]))
                and (key := UNIT_ALIASES.get(clean(row[2])))):
            fields[key] = str(amount(row[1]))
    sites = site_rows(sample)
    if set(sites) >= set(range(1,19)):
        fields.update(plots([[pos,*sites[pos][:2]] for pos in range(1,19)], capital=True))
    for pos,(kind,level,_) in sites.items():
        if pos>18:
            fields[f"site.{pos}"] = dict(position=pos,kind=kind,level=level)
    for slot in sample.get("vacant", ()):
        if slot and slot.isdecimal() and 19 <= int(slot) <= 38:
            pos = int(slot)
            if pos in sites:
                raise ValueError("Canlı bina konumu hem dolu hem boş görünüyor.")
            fields[f"site.{pos}"] = dict(position=pos, kind="boş", level=None)
    if (queue := queue_rows(sample)) is not None:
        fields["construction_rows"] = queue
    digest = sha256(json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    missing = set(("plots","capacity","granary","construction_rows","capital","tribe","population",
                   *(f"net_hourly{i}" for i in range(4)),*(f"stock{i}" for i in range(4)))) - fields.keys()
    return GameDraft(identity, "Gerçek", stamp, digest, fields, tuple(sorted(missing)), live=True)


@dataclass(frozen=True)
class LiveQuote:
    operation: object
    url: str
    level: int
    cost: tuple
    seconds: int
    amount_name: str | None
    expires: datetime


class LiveQueueBusy(NotWritten):
    """Canlı kuyruk okunabildi ve yeni işlem için uygun değil."""


class LiveBrowser:
    def __init__(self, page, *, stop=None, profile=PROFILE_A):
        self.page = page
        self.stop = stop or Event()
        self.profile = profile

    def sample(self, village=None):
        if self.stop.is_set() or self.page.is_closed() or self.page.context.pages != [self.page]:
            raise NotWritten("Yetkili canlı oturum durduruldu veya kapalı.")
        # Manuel giriş sırasında eşzamanlı sürücünün adres olayları bekleyebilir.
        # Adresi ve ekranı aynı sayfa değerlendirmesinde doğrula.
        data = self.page.locator("html").evaluate(SCREEN, {"origin": self.profile.origin, "player": self.profile.account[1],
                                                          "paths": PAGE_PATHS}, timeout=TIMEOUT)
        if self.stop.is_set() or self.page.is_closed() or self.page.context.pages != [self.page]:
            raise NotWritten("Yetkili canlı oturum durduruldu veya kapalı.")
        if data is None:
            raise NotWritten(f"Tarayıcı {self.profile.account[1]} için izinli oyun ekranında değil.")
        if data["security"]:
            self.stop.set()
            raise SecurityStop("Giriş veya güvenlik ekranı görüldü.")
        try:
            check_security(data["securityText"])
        except SafetyStop as exc:
            self.stop.set()
            raise SecurityStop(str(exc)) from exc
        names = [name for name,_ in data["villages"]]
        if (data["title"].strip() != self.profile.account[0] or not data["owner"] or not names
                or len(names) != len(set(names)) or data["active"] not in names
                or village is not None and data["active"] != village):
            raise NotWritten("Canlı hesap veya etkin köy doğrulanamadı.")
        return data

    def _page(self, path, village):
        current = self.sample(village)
        if current["path"] != path:
            self.page.goto(self.profile.origin+path, wait_until="domcontentloaded", timeout=TIMEOUT)
            return self.sample(village)
        return current

    def select(self, village):
        before = self.sample()
        if before["active"] == village:
            return before
        if village not in {name for name,_ in before["villages"]}:
            raise NotWritten("Köy, doğrulanmış hesap listesinde bulunamadı.")
        link = self.page.locator("#villageBoxes").get_by_role("link", name=village, exact=True)
        if link.count() != 1 or not link.is_visible():
            raise NotWritten("Köy bağlantısı tekil ve görünür değil.")
        target = link.evaluate("element => element.href", timeout=TIMEOUT)
        scoped_url(target, self.profile.origin)
        if urlsplit(target).path not in ("/resources", "/village", urlsplit(self.page.url).path):
            raise NotWritten("Köy geçiş bağlantısı izinli ekrana gitmiyor.")
        scoped_url(self.page.url, self.profile.origin)
        link.click(timeout=TIMEOUT)
        self.page.wait_for_function("""expected => {
            const inputs = [...document.querySelectorAll('#villageBoxes input[type=text],#villageBoxes input:not([type])')]
                .filter(element=>element.getClientRects().length);
            return inputs.length===1 && inputs[0].value.trim()===expected;
        }""", arg=village, timeout=TIMEOUT)
        return self.sample(village)

    def scan(self, *, cancel=None):
        if cancel is not None and cancel.is_set():
            return ()
        initial = self.sample()
        drafts = []
        for village,_ in initial["villages"]:
            if cancel is not None and cancel.is_set():
                return ()
            self.select(village)
            resources = self._page("/resources", village)
            stamp = datetime.now(timezone.utc)
            if cancel is not None and cancel.is_set():
                return ()
            center = self._page("/village", village)
            if resources["villages"] != center["villages"] or initial["villages"] != center["villages"]:
                raise NotWritten("Tarama sırasında köy listesi veya koordinatlar değişti.")
            resources["slots"] += center["slots"]
            resources["vacant"] = center["vacant"]
            if not all(resources["caps"]):
                resources["caps"] = [a or b for a,b in zip(resources["caps"],center["caps"],strict=True)]
            drafts.append(to_draft(resources, stamp, self.profile))
        if cancel is not None and cancel.is_set():
            return ()
        self.select(initial["active"])
        self._page("/resources", initial["active"])
        return tuple(drafts)

    def _button(self, operation):
        target = operation.target[3] if operation.kind is not Kind.TRAIN else None
        name = "Eğit" if target is None else re.compile(rf"^(?:Bu seviyeye geliştir|Upgrade to level)\s*:?\s*{target}$", re.I)
        button = self.page.get_by_role("button", name=name, exact=True)
        if button.count()!=1 or not button.is_visible() or not button.is_enabled():
            raise NotWritten("İzinli, kullanılabilir ve tekil işlem düğmesi bulunamadı.")
        return button

    def _inspect(self, operation):
        data = self.sample(operation.identity[2])
        button = self._button(operation)
        target = button.evaluate("""element => element.hasAttribute('formaction')
            ? element.formAction : (element.form?.action || '')""", timeout=TIMEOUT)
        if target and (urlsplit(target).scheme, urlsplit(target).netloc) != ("https", urlsplit(self.profile.origin).netloc):
            raise NotWritten("İşlem formu izinli sunucuya ait değil.")
        quoted = button.evaluate(OFFER, operation.kind is Kind.TRAIN, timeout=TIMEOUT)
        if not quoted:
            raise NotWritten("Görünür fiyat, süre veya eğitim alanı doğrulanamadı.")
        cost = tuple(map(amount, quoted["cost"]))
        quantity = dict(operation.expected).get("count", 1)
        total = tuple(c * quantity for c in cost)
        if total != operation.cost:
            raise NotWritten("Canlı maliyet stratejideki teklifle uyuşmuyor.")
        if any(amount(have) < need + reserve for have,need,reserve in zip(data["stock"],total,operation.reserve,strict=True)):
            raise NotWritten("Görünür stok ve rezerv işlemi karşılamıyor.")
        return button, total, seconds(quoted["time"]) * quantity, quoted.get("input")

    def prepare(self, operation, *, automatic=False):
        if (operation.identity[:2] != self.profile.account or operation.kind not in KINDS or operation.gold
                or self.profile.test_hours and operation.kind is Kind.TRAIN):
            raise NotWritten("İşlem seçili canlı hesabın yetkisiyle uyuşmuyor.")
        training = operation.kind is Kind.TRAIN
        if training:
            expected = dict(operation.expected)
            if (expected.get("unit") != "gauls-1" or type(expected.get("count")) is not int
                    or expected["count"] < 1 or len(operation.target)!=2):
                raise NotWritten("İlk canlı eğitim kapsamı kışladaki Falanks ile sınırlı.")
            position, level = operation.target
            kind = "kışla"
        else:
            if len(operation.target)!=4:
                raise NotWritten("Yükseltme için konum, tür ve hedef seviyesi gerekli.")
            position, kind, level, target = operation.target
            if target != level+1 or (kind in FIELDS) != (operation.kind is Kind.FIELD_UPGRADE):
                raise NotWritten("Yükseltme türü veya hedef seviyesi geçersiz.")
        village = operation.identity[2]
        self.select(village)
        if not training or automatic:
            resources = self._page("/resources", village)
            if automatic and self.profile.test_hours and resources["language"].lower().split("-")[0] not in ("tr", "en"):
                raise NotWritten("10 saatlik test için Edge’de oyun dilini Türkçe veya İngilizce seçin.")
            if not training:
                queue = queue_rows(resources)
                if automatic and queue:
                    raise LiveQueueBusy("Canlı inşaat kuyruğu dolu.")
                if queue != []:
                    raise NotWritten("Canlı inşaat kuyruğunun boş olduğu doğrulanmadı.")
            if automatic:
                needed = (expected["count"] * KNOW["units"]["gauls-1"]["upkeep"] if training
                          else crop_needed(kind, catalog_level(kind, 1)["population"] if kind in FIELDS and level == 0
                                           else upgrade(kind, level)["population_add"]))
                if needed and (not resources["free"] or amount(resources["free"], signed=True) < needed):
                    raise NotWritten("Canlı serbest tahıl otomatik işleme yetmiyor veya okunamadı.")
        screen = self._page("/resources" if kind in FIELDS else "/village", village)
        actual = site_rows(screen).get(position)
        if not actual or actual[:2] != (kind, level):
            raise NotWritten("Canlı bina konumu, türü veya seviyesi değişti.")
        code = actual[2]
        address = f"{self.profile.origin}/building?id={code}&inslot={position}"
        self.page.goto(address, wait_until="domcontentloaded", timeout=TIMEOUT)
        building = self.sample(village)
        if automatic and training:
            if building["training"]:
                raise LiveQueueBusy("Kışla eğitim kuyruğu dolu.")
            if building["training"] is None:
                raise NotWritten("Otomatik eğitim için kışla kuyruğunun boşluğu doğrulanmadı.")
        query = parse_qs(scoped_url(self.page.url, self.profile.origin).query)
        if query.get("id") != [str(code)] or query.get("inslot") != [str(position)]:
            raise NotWritten("Açılan bina ekranı planla eşleşmiyor.")
        heading = re.fullmatch(r"(.+?)\s+(?:Seviye|Level)\s+(\d+)", normalized(building["heading"] or ""), re.IGNORECASE)
        if not heading or QUEUE_NAMES.get(clean(heading[1])) != kind or int(heading[2]) != level:
            raise NotWritten("Bina ekranındaki görünen tür ve seviye planla eşleşmiyor.")
        _, cost, duration, input_name = self._inspect(operation)
        return LiveQuote(operation, address, level, cost, duration, input_name,
                         datetime.now(timezone.utc)+timedelta(seconds=30))

    def execute(self, quote, journal, *, automatic=False, cancel=None):
        operation = quote.operation
        # Onaydan sonra köy, seviye, kuyruk, tutar ve canlı fiyat yeniden okunur.
        if datetime.now(timezone.utc) >= quote.expires:
            raise NotWritten("Canlı teklif eskidi. Yeniden inceleyin.")
        current = self.prepare(operation, automatic=automatic)
        if (current.url,current.level,current.cost,current.seconds,current.amount_name) != (
                quote.url,quote.level,quote.cost,quote.seconds,quote.amount_name):
            raise NotWritten("Canlı teklif değişti. Yeniden inceleyin.")
        button, _, _, _ = self._inspect(operation)
        training = operation.kind is Kind.TRAIN
        before = self.sample(operation.identity[2])
        if automatic and training and before["training"] != []:
            raise NotWritten("Otomatik eğitim için kışla kuyruğu değişti.")
        if training:
            inputs = self.page.locator("input").all()
            fields = [node for node in inputs if node.get_attribute("name") == current.amount_name and node.is_visible()]
            if len(fields)!=1:
                raise NotWritten("Eğitim adet alanı değişti.")
            value = str(dict(operation.expected)["count"])
            fields[0].fill(value, timeout=TIMEOUT)
            if fields[0].input_value(timeout=TIMEOUT) != value:
                raise NotWritten("Eğitim adedi doğrulanamadı.")
        self.sample(operation.identity[2])
        if self.page.url != current.url:
            raise NotWritten("Canlı hedef sayfası değişti.")
        button, cost, duration, input_name = self._inspect(operation)
        if (cost, duration, input_name) != (current.cost, current.seconds, current.amount_name):
            raise NotWritten("Canlı fiyat veya süre son denetimde değişti.")
        if datetime.now(timezone.utc) >= quote.expires:
            raise NotWritten("Canlı teklif yazımdan önce eskidi.")
        if cancel is not None and cancel.is_set():
            raise NotWritten("Canlı robot durduruldu.")
        journal.reserve(operation)
        try:
            final = self.sample(operation.identity[2])
            if (self.page.url != current.url or datetime.now(timezone.utc) >= quote.expires
                    or automatic and training and final["training"] != []
                    or cancel is not None and cancel.is_set()):
                return "Belirsiz • Gönderim kesildi. İşlem kaydını inceleyin."
            button.click(timeout=TIMEOUT)
            self.page.wait_for_load_state("domcontentloaded", timeout=TIMEOUT)
            if training:
                after = self.sample(operation.identity[2])
                if before["training"] is not None and after["training"] is not None:
                    from collections import Counter
                    added = Counter(after["training"]) - Counter(before["training"])
                    count = dict(operation.expected)["count"]
                    if sum(added.values()) == 1 and any(re.search(
                            rf"(?:^|\s){count}\s+(?:Falanks|Phalanx)(?:\s|$)",normalized(row),re.I)
                            for row in added):
                        journal.confirm(operation, {"target": operation.target, "added": list(added.elements())})
                        return "Doğrulandı • Falanks eğitim kuyruğuna alındı"
                return "Belirsiz • Eğitim kuyruğunu inceleyin. Yeniden gönderim kilitli."
            target = operation.target[3]
            kind = operation.target[1]
            path = "/resources" if kind in FIELDS else "/village"
            village = operation.identity[2]
            from playwright.sync_api import Error
            try:
                after = self._page(path, village)
            except Error as exc:
                if "net::ERR_ABORTED" not in str(exc):
                    raise
                # Oyunun yönlendirmesi aynı ekrana giden gözlem isteğini kesebilir.
                address = re.compile(re.escape(self.profile.origin + path) + r"(?:[?#].*)?$")
                self.page.wait_for_url(address, wait_until="domcontentloaded", timeout=TIMEOUT)
                after = self.sample(village)
                if after["path"] != path:
                    raise NotWritten("Yükseltme makbuzunun ekranı doğrulanamadı.")
            completed = site_rows(after).get(operation.target[0], (None, None))[:2] == (kind,target)
            queue = queue_rows(after)
            queued = queue is not None and any(
                row[:2] == [kind, target] and slot == str(operation.target[0])
                for row, slot in zip(queue, after["queueSlots"], strict=True)
            )
            if completed or queued:
                journal.confirm(operation, {"target": operation.target,
                                            "result": "tamamlandı" if completed else "kuyrukta"})
                return "Doğrulandı • yükseltme tamamlandı" if completed else "Doğrulandı • yükseltme kuyruğa alındı"
        except (NotWritten, SecurityStop, ValueError) as exc:
            return f"Belirsiz • Sonuç yeniden gönderilmeden incelenmeli. {exc}"
        except Exception:
            return "Belirsiz • Makbuz bağlantısı veya yerel kayıt kesildi. Yeniden gönderim kilitli."
        return "Belirsiz • Yükseltme sonucu doğrulanamadı. Yeniden gönderim kilitli."
