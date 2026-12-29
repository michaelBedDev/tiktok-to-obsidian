# TikTok → Obsidian

[![tests](https://github.com/michaelBedDev/tiktok-to-obsidian/actions/workflows/tests.yml/badge.svg)](https://github.com/michaelBedDev/tiktok-to-obsidian/actions/workflows/tests.yml)

**Guardaste 1.300 TikToks "para luego". Nunca volviste a verlos.**

Este es un plugin de [Claude Code](https://claude.com/claude-code) que los ve por ti y apunta lo que importa en las notas que ya tienes.

No es una lista de enlaces. Si un vídeo dice *"mete la Suica en Apple Wallet antes de aterrizar"*, eso acaba como una línea en tu nota del viaje a Japón, con el enlace al vídeo. Diez vídeos que dicen lo mismo se quedan en una línea.

[English](README.md)

## Antes y después

**Antes:** una colección de TikTok llamada *Japón* con 253 vídeos.

**Después:** una nota como esta, y otra de archivo con todos los vídeos, a una frase cada uno:

```markdown
## Antes de ir
- [ ] 🛂 Rellenar **Visit Japan Web** en casa: aterrizas con el QR y pasas por la cola rápida · [vídeo](…) · [vídeo](…)
- [ ] 🏨 **Reservar los hoteles antes que los vuelos**, con cancelación gratis: suben más rápido · [vídeo](…)

## Moverse
- 🎫 **El JR Pass ya casi nunca compensa** para Tokio–Kioto–Osaka: usa la Suica y paga cada viaje · [vídeo](…)
- 🗻 **El Fuji desde el Shinkansen:** de Tokio a Kioto, lado derecho (**asiento E**) · [vídeo](…)
```

Vale para cualquier colección: canciones para el piano (con los acordes leídos de la pantalla), ajustes de impresión 3D, recetas, ejercicios…

## Cómo funciona

```
  TU NAVEGADOR, con TikTok abierto
              │  tu sesión, sin contraseña
              ▼
      ┌───────────────┐
      │ 1. sync       │  tus colecciones,
      │               │  solo los vídeos nuevos
      └───────┬───────┘
              ▼
      ┌───────────────┐  lo que dicen: subtítulos o Whisper
      │ 2. extract    │  lo que pone en pantalla: OCR
      │               │  el sitio etiquetado
      └───────┬───────┘
              ▼
      ┌───────────────┐
      │ 3. Claude     │  se queda con lo útil
      │ lee el texto  │  y junta lo repetido
      └───────┬───────┘
              ▼
      ┌───────────────┐
      │ 4. tus notas  │  una línea por consejo, con su enlace,
      │               │  y una nota de archivo por colección
      └───────────────┘
```

Los pasos 1 y 2 se hacen en tu ordenador. En el 3, a Claude le llega el texto, no el vídeo.

- **Solo lo nuevo cada vez.** Un vídeo está hecho si su enlace está en la carpeta de archivo.
- **Tus notas y tu estilo.** Lee tu vault antes y la primera vez te propone dónde va cada colección.
- **¿Por qué no la exportación oficial?** La de TikTok trae tus favoritos y los *nombres* de las colecciones, pero no qué vídeo está en cada una.
- **Privado.** Las cookies se leen en tu ordenador y solo se mandan a tiktok.com. Los vídeos se borran nada más procesarlos. Los scripts no suben nada y apagan la telemetría de las librerías que usan. Claude sí lee los textos extraídos y tus notas, como en cualquier sesión de Claude Code.

## Dónde funciona

| Sistema | Estado |
| --- | --- |
| Linux | Probado: 260 vídeos seguidos sin un fallo |
| macOS 15 o posterior, Apple Silicon | Sin probar todavía. [Cuéntame qué tal](https://github.com/michaelBedDev/tiktok-to-obsidian/issues) |
| macOS con Intel | No: una de las librerías ya no lo admite |
| Windows | No |

Lee **las colecciones, no los favoritos sueltos**. Si guardas sin colección, mete antes esos vídeos en una desde TikTok.

## Instalar

Necesitas [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/) y ffmpeg. Una gráfica NVIDIA acelera Whisper, pero no es obligatoria.

Pega esto en la terminal:

```bash
claude plugin marketplace add michaelBedDev/tiktok-to-obsidian && claude plugin install tiktok-to-obsidian@michaelbeddev
```

Con la sesión de TikTok abierta en tu navegador, abre Claude Code y dile:

> Pasa mis TikToks guardados a mi vault de Obsidian en ~/Notas

La primera vez pregunta el navegador y a qué nota va cada colección. Después basta con *"actualiza mis TikToks"*.

Las opciones (navegador, idioma, Whisper, OCR) están explicadas en el [README en inglés](README.md#configuration).

## Qué esperar

- Entre 5 y 15 segundos por vídeo, en segundo plano. Los de música tardan más.
- Mi primera vez: 1.324 vídeos en 44 colecciones, un par de horas de extracción y una sesión larga de Claude. Después solo mira lo nuevo.
- Los vídeos borrados o privados se saltan y se reintentan la próxima vez.

## Avisos

- Usa partes internas de la web de TikTok, que pueden cambiar sin aviso. Solo lee **tu** cuenta, con **tu** sesión.
- No redistribuye vídeos de nadie: tus notas solo enlazan a ellos.
- Mira si las condiciones de TikTok te lo permiten. Úsalo bajo tu responsabilidad.

## Colaborar

Empezó como una herramienta para mi viaje, así que hay mucho que mejorar: favoritos sueltos, otras webs, macOS. En [CONTRIBUTING.md](CONTRIBUTING.md) está cómo ayudar, y en [CHANGELOG.md](CHANGELOG.md), los cambios de cada versión.

Licencia [MIT](LICENSE).
