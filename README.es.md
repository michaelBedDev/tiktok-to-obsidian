# TikTok → Obsidian

**Guardaste 1.300 TikToks "para luego". Nunca volviste a verlos.**

Este es un plugin de [Claude Code](https://claude.com/claude-code) que los ve por ti y apunta lo que importa en las notas que ya tienes.

No es una lista de enlaces. Si un vídeo dice *"mete la Suica en Apple Wallet antes de aterrizar"*, eso acaba como una línea en tu nota del viaje a Japón, con el enlace al vídeo. Diez vídeos que dicen lo mismo se quedan en una línea.

[English](README.md)

## Cómo funciona

1. Con tu sesión del navegador lista tus colecciones de TikTok y sus vídeos (solo los nuevos).
2. De cada vídeo saca la descripción, lo que se dice (subtítulos de TikTok o Whisper) y el texto en pantalla (OCR).
3. Claude lo lee y escribe:
   - lo útil, en tus notas de siempre (consejos, sitios, canciones, herramientas…);
   - una nota de archivo por colección, con una frase por vídeo.

- **Solo lo nuevo cada vez:** un vídeo está hecho si su enlace está en la carpeta de archivo.
- **Tus notas y tu estilo:** lee tu vault antes y la primera vez te propone dónde va cada colección.
- **¿Por qué no el export oficial?** El de TikTok trae tus favoritos y los *nombres* de las colecciones, pero no qué vídeo está en cada una.
- **Privado:** las cookies se leen en local y solo van a tiktok.com; los vídeos se borran nada más procesarlos. Los scripts no suben nada y apagan la telemetría de las librerías que usan. Claude sí lee los textos extraídos y tus notas, como en cualquier sesión de Claude Code.

## Instalar

Necesitas [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/) y ffmpeg. Una gráfica NVIDIA acelera Whisper, pero no es obligatoria.

```
/plugin marketplace add michaelBedDev/tiktok-to-obsidian
/plugin install tiktok-to-obsidian@tiktok-to-obsidian
```

Con la sesión de TikTok abierta en tu navegador, dile a Claude:

> Pasa mis TikToks guardados a mi vault de Obsidian en ~/Notas

La primera vez pregunta el navegador y a qué nota va cada colección. Después basta con *"actualiza mis TikToks"*.

## Avisos

Usa endpoints internos de la web de TikTok, que pueden cambiar. Solo lee **tu** cuenta con **tu** sesión y no redistribuye vídeos de nadie: tus notas solo enlazan a ellos. Úsalo bajo tu responsabilidad.

Licencia MIT.
