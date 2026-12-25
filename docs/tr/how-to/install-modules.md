# VGameKit Modülleri Nasıl Kurulur

## Genel Bakış

VGameKit iki ayrı assembly-definition modülüne ayrılmıştır. Her modülün kendine özgü paket bağımlılıkları vardır. Bu rehber, Unity 6 projesine nasıl ekleneceğini adım adım açıklar.

**Ön Koşullar:** Unity 6000.3.7f1, OpenUPM CLI veya manuel `manifest.json` düzenleme.

---

## Modüller

| Modül | Assembly | Amaç |
|-------|----------|------|
| `VGameKit.Runtime` | `VGameKit.Runtime.asmdef` | Çekirdek çalışma zamanı: DI kapsamları, menüler, spawner, process flows, loglama |
| `VGameKit.IO.Runtime` | `VGameKit.IO.Runtime.asmdef` | `JSonKit` ile JSON kalıcılığı |

---

## Adım 1 — Scoped registry ekle

`Packages/manifest.json` dosyasını açın ve OpenUPM scoped registry henüz yoksa ekleyin:

```json
{
  "scopedRegistries": [
    {
      "name": "package.openupm.com",
      "url": "https://package.openupm.com",
      "scopes": [
        "com.cysharp",
        "jp.hadashikick.vcontainer",
        "jillejr.newtonsoft.json-for-unity"
      ]
    }
  ]
}
```

---

## Adım 2 — Temel bağımlılıkları ekle

Tüm modüller aşağıdaki paketlere bağımlıdır. `dependencies` bloğuna ekleyin:

```json
{
  "dependencies": {
    "jp.hadashikick.vcontainer": "1.17.0",
    "com.cysharp.unitask": "2.5.10",
    "com.cysharp.messagepipe": "1.8.1",
    "com.cysharp.messagepipe.vcontainer": "1.8.1",
    "jillejr.newtonsoft.json-for-unity": "13.0.102"
  }
}
```

---

## Adım 3 — VGameKit modüllerini ekle

Modülleri **Package Manager > + > Add package from Git URL** aracılığıyla kurun veya doğrudan `Packages/manifest.json` dosyasındaki `dependencies` bloğuna ekleyin.

### manifest.json ile (önerilen — yalnızca ihtiyacınız olan modülleri ekleyin)

```json
{
  "dependencies": {
    "com.cngz.vgamekit":            "https://github.com/CengizKuscu/VGameKit.git?path=Assets/VGameKit#v0.0.5",
    "com.cngz.vgamekit.io":         "https://github.com/CengizKuscu/VGameKit.git?path=Assets/VGameKit.IO#v0.0.5"
  }
}
```

- `com.cngz.vgamekit` — her zaman gereklidir (core runtime)
- `com.cngz.vgamekit.io` — JSON kalıcılığı için gereklidir

### Package Manager arayüzü ile

1. **Window > Package Manager** açın.
2. **+** → **Add package from Git URL** tıklayın.
3. İhtiyacınız olan her modül için Git URL'sini yapıştırın (yukarıdaki listeden).

Unity paketi doğrudan GitHub'dan indirir. Hiçbir dosyanın elle kopyalanması gerekmez.

---

## Koşullu derleme sembolleri

| Sembol | Kim tanımlar | Etkisi |
|--------|-------------|--------|
| `GAMEKIT_LOG` | **Player Settings > Scripting Define Symbols** içinde manuel eklenmeli | `GKLog.Log` çağrılarını etkinleştirir; release buildlerden çıkarın |

---

## Ayrıca Bkz.

- [Loglama referansı](../reference/api/logging.md)
- [Konfigürasyon referansı](../reference/api/configuration.md)
- [Lifetime Scopes referansı](../reference/api/lifetime-scopes.md)
