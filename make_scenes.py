#!/usr/bin/env python3
"""content.json'daki hikâyelere 'sahneler' (çizgi film planı) ekler. Bir kez çalıştırılır."""
import json, re
SP = {
"00":["koy|| adam:n:w cocuk:h:h:ekmek","sehir:dusk|kalp| cocuk:h:h:ekmek kopek","koy:dusk|soru| adam:t:i cocuk:n:i","koy:dusk|| cocuk:h:i adam:t:i","sehir:night|dua,kalp| adam:h:p"],
"01":["dukkan:night|| bakkal:n:h:para","dukkan|soru| cocuk:t:i bakkal:n:i","dukkan|| bakkal:h:p cocuk:n:i","dukkan|isik,dua| bakkal:h:i","sehir||kalp,yildiz| bakkal:h:c cocuk:h:c"],
"02":["hastane:night|| doktor:w:f","hastane|dua| hemsire:h:i doktor:s:i","hastane|fikir| doktor:t:i","hastane|kalp,yildiz| anne:h:c doktor:h:i cocuk:h:i","hastane|yildiz| doktor:h:c hemsire:h:i"],
"03":["koy:day|| baba:a:i adam:a:i","kar|kar| adam:n:w:supurge","kar|unlem| baba:k:i","kar:dusk|kar| baba:h:h:corba","kar:dusk|kalp| baba:h:c adam:h:c","kar:dusk|yildiz,kalp| baba:h:i adam:h:i"],
"04":["tarla|| ciftci:n:w","tarla|soru| genc:t:p ciftci:n:i","tarla:dusk|| ciftci:h:p","tarla:dusk|| ciftci:h:i","tarla:dusk|yildiz,dua| ciftci:h:c"],
"05":["ic:dusk|| kiz:h:i anne:n:i:seccade","ic|| kiz:h:w:seccade","ic|soru| anne:t:i kiz:n:i:seccade","ic|| kiz:h:p anne:n:i","ic|gozyasi,kalp| anne:s:i kiz:h:i","ic:dusk|dua,kalp| anne:h:c kiz:h:c"],
"06":["col|| tuccar:w:w","col|| tuccar:s:i kopek","col||soru| tuccar:t:i ciftci:h:h:bardak","col:dusk|| ciftci:h:p tuccar:n:i","koy:day|yildiz| tuccar:h:p ciftci:h:i","koy|kalp,yildiz| tuccar:h:c ciftci:h:c"],
"07":["sinif|| ogretmen:h:h:bardak ogrenci:t:i","sinif|soru| ogrenci:t:i ogrenci:n:i","sinif|| ogretmen:h:p:bardak ogrenci:t:i","sinif|| ogretmen:n:h:bardak","sinif|fikir| ogretmen:n:s ogrenci:t:i","sinif|dua,yildiz| ogretmen:h:c ogrenci:h:c"],
"08":["sehir|| berber:h:i baba:h:i","sehir|| berber:h:p baba:n:i","sehir:dusk|| hoca:s:i baba:s:i genc:s:i","sehir:dusk|dua,kalp| baba:h:i genc:h:i berber:h:i"],
"09":["koy:dusk|| genc:s:w","bahce|| dede:h:h:tohum genc:n:i","bahce|yildiz| genc:h:h:fidan","bahce|| dede:l:i genc:h:i","bahce|| dede:h:p genc:t:i","bahce|isik,dua| dede:h:i","bahce|yildiz,kalp| genc:h:c dede:h:c"],
"10":["sehir|| kadin:n:w:cuzdan","sehir|para| kadin:w:h:cuzdan","sehir|soru| kadin:n:h:cuzdan adam:k:i","sehir|| kadin:h:i adam:t:i","ic:night|dua| kadin:h:i","sehir:dusk|yildiz| kadin:h:c adam:h:c"],
"11":["ic|soru| baba:n:p cocuk:t:i","ic|| cocuk:s:i","ic|| baba:n:h:bardak cocuk:w:i","ic|| baba:h:i cocuk:h:h:kitap","ic:dusk|isik,yildiz| baba:h:i cocuk:h:c"],
"12":["koy:day|| firinci:h:h:ekmek","koy|| cocuk:w:i firinci:n:i:ekmek","koy|| firinci:h:i cocuk:h:h:ekmek","sehir:dusk|| firinci:h:i genc:h:p:ekmek","sehir:dusk|kalp,yildiz| genc:h:c firinci:h:c"],
"13":["sehir|| genc:w:w","dukkan|| ciftci:h:h:saat genc:n:i","dukkan|fikir| genc:t:i:saat","cami:dusk|| genc:h:i hoca:h:i","koy:dusk|yildiz| genc:h:c anne:h:i"],
"14":["koy|| muhtar:n:p genc:s:i","koy|unlem| baba:a:i adam:a:i muhtar:n:i","koy|| muhtar:n:p","koy|soru| muhtar:t:i genc:t:i","koy:dusk|| baba:s:i adam:s:i genc:h:i","koy:dusk|yildiz| muhtar:h:c genc:h:c baba:h:i"],
"15":["ic|soru| cocuk:t:i anne:n:h","ic|| anne:h:i cocuk:n:i","ic:dusk|kalp| cocuk:h:i anne:h:i","ic|| cocuk:h:i anne:h:i","ic:dusk|dua,yildiz| anne:h:c cocuk:h:c"],
"16":["ic:night|| adam:s:f","cami:dusk|| hoca:h:p adam:s:i","cami:night|dua| adam:n:i","cami:dusk|isik| adam:h:i","cami:dusk|yildiz,dua| adam:h:c hoca:h:i"],
"17":["sinif|soru| ogrenci:t:i hoca:n:i","sinif|| hoca:h:p","sinif|fikir| hoca:h:i ogrenci:t:i","sinif|yildiz| ogrenci:h:c hoca:h:i"],
"18":["sehir|| kiz:s:w","sehir:dusk|| kiz:s:i nine:h:i","sehir:dusk|kalp| kiz:h:i nine:h:i","sehir:dusk|kalp,yildiz| kiz:h:c nine:h:c"],
"19":["col|| tuccar:w:w kopek","col|| hoca:h:p tuccar:t:i","col:dusk|| tuccar:h:i","col:night|dua| tuccar:h:i"],
"20":["koy|| isci:n:w patron:n:i","ic|soru| patron:t:p isci:n:i","ic|| isci:h:i patron:t:i","ic|fikir,yildiz| patron:h:i isci:h:i","ic|para,yildiz| patron:h:c isci:h:c"],
"21":["koy:dusk|| nine:h:w","koy|soru| genc:t:i nine:n:i","koy:dusk|| nine:h:p genc:t:i","cami:dusk|fikir| genc:h:i nine:h:i","cami:dusk|yildiz,dua| nine:h:c genc:h:c"],
"22":["sehir|| cocuk:h:h:kedi","ic|| baba:h:i cocuk:h:h:kedi","ic:dusk|kalp| baba:h:h:bardak cocuk:h:i kedi","koy:dusk|kalp,yildiz| cocuk:h:c baba:h:i"],
"23":["koy|| adam:n:w","koy:dusk|| adam:w:i","ic|| dede:h:p adam:s:i","ic|kalp| dede:h:i adam:h:i","ic|kalp,yildiz| dede:h:c adam:h:c"],
"24":["sinif|| ogretmen:h:p ogrenci:s:i","sinif||yildiz| ogretmen:h:i ogrenci:h:i","sinif:dusk|| ogretmen:h:i ogrenci:n:i","sinif:dusk|kalp| ogretmen:h:h:kitap ogrenci:h:i","sinif:dusk|kalp,yildiz| ogretmen:h:c ogrenci:h:c"],
"25":["hastane:night|| anne:w:i cocuk:s:i","hastane|kalp| anne:h:i cocuk:h:i","bahce:day|yildiz| anne:h:i cocuk:h:i","bahce|dua,kalp| anne:h:c cocuk:h:c"],
"26":["koy|| baba:n:w genc:n:w","koy|| baba:n:p genc:s:i","koy|unlem| genc:a:i baba:n:i","koy:dusk|kalp| baba:h:c genc:h:c"],
"27":["ic:night|soru| adam:w:i","cami:dusk|| hoca:h:p adam:t:i","cami:dusk|| hoca:n:p adam:n:i","cami:dusk|fikir| adam:h:i","cami:dusk|yildiz,dua| adam:h:c hoca:h:i"],
"28":["koy:day|| dede:n:p adam:n:i baba:n:i","koy|soru| adam:t:i baba:n:i dede:n:i","koy:dusk|yildiz| dede:h:c"],
"29":["koy|| adam:a:i:para","sehir:dusk|| genc:s:i adam:s:i","ic:night|| genc:s:i baba:s:i","koy:dusk|| dede:h:i baba:h:i adam:h:i nine:h:i","koy:dusk|dua,yildiz| dede:h:c"],
"30":["ic:night|| genc:s:f","ic:day|| dede:n:p genc:s:i","ic|soru| genc:t:i dede:h:i","ic|| dede:h:p genc:t:i","ic:day|fikir| dede:h:p","bahce|yildiz,dua| genc:h:c dede:h:c"],
}
def parse(spec):
    bgz, fx, chars = [p.strip() for p in spec.split("|")] if spec.count("|") == 2 else None
    return bgz, fx, chars
def build():
    d = json.load(open("content.json"))
    for it in d:
        if it["tur"] != "hikaye": continue
        key = it["id"].rsplit("-", 1)[1]
        ss = [x for x in re.split(r"(?<=[.?!])\s+", it["metin"]) if x]
        spec = SP[key]
        assert len(ss) == len(spec), (key, len(ss), len(spec))
        sc = []
        for text, s in zip(ss, spec):
            parts = s.split("|"); bgz, chars, fx = parts[0], parts[-1], ",".join(parts[1:-1])
            bg, _, z = bgz.strip().partition(":")
            cl = []
            for tok in chars.split():
                p = tok.split(":"); e = {"k": p[0], "y": p[1] if len(p) > 1 and p[1] else "n", "poz": p[2] if len(p) > 2 and p[2] else "i"}
                if len(p) > 3 and p[3]: e["nesne"] = p[3]
                cl.append(e)
            FXN = {"kalp","yildiz","soru","unlem","fikir","kar","yagmur","isik","para","dua","gozyasi"}
            sc.append({"bg": bg or "koy", "zaman": z or "day", "metin": text, "karakterler": cl,
                       "fx": [x for x in fx.replace(" ", "").split(",") if x]})
        it["sahneler"] = sc
    json.dump(d, open("content.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("tamam")
if __name__ == "__main__": build()
