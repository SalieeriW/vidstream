# Práctica 5 - Plataforma de Video Streaming con RAG Multilingüe

**Practica 05**

**Alumnos:** Songhe Wang, Hongda Zhu

## Introducción

Este proyecto implementa una plataforma de video streaming educativo con capacidades de RAG (Retrieval-Augmented Generation) multilingüe. El sistema integra transcodificación adaptativa MPEG-DASH, transcripción automática mediante Whisper, generación de embeddings semánticos, y un sistema de chat conversacional basado en recuperación de contexto. Soporta procesamiento y consulta en tres idiomas: inglés, español y catalán.

**Arquitectura del sistema:**

1. **REST Service** (Java/Jakarta EE): API REST para gestión de recursos multimedia y cursos
2. **Web Client** (JSP/Servlets): Interfaz de usuario web
3. **Python Services** (FastAPI): Servicios de STT, embeddings y generación de lenguaje natural

**Funcionalidades principales:**

- Streaming adaptativo MPEG-DASH con tres niveles de calidad (360p, 720p, 1080p)
- Pipeline de procesamiento asíncrono: extracción de audio, transcripción, chunking, vectorización, generación de notas
- Sistema de chat RAG con recuperación semántica de contexto
- Búsqueda por similitud vectorial en espacio de embeddings de 768 dimensiones
- Generación automática de material didáctico en múltiples idiomas

## Estructura del proyecto

```
practica5/
├── pom.xml                    (Parent POM)
├── rest-service/              (Backend REST - WAR)
│   └── src/main/java/
│       ├── database/          (VideoDAO, CourseDAO, TranscriptDAO, CourseNotesDAO...)
│       ├── rest/              (VideoRestService, CourseRestService, AuthRestService)
│       ├── service/           (TranscodingService, CourseProcessingService)
│       ├── security/          (JwtProvider, JwtFilter)
│       └── util/              (JsonSerializer)
│
├── web-client/                (Frontend - WAR)
│   └── src/main/
│       ├── java/servlet/      (uploadVideo, playerVideo, chat, createCourse...)
│       └── webapp/jsp/        (player.jsp, chat.jsp, viewNotes.jsp...)
│
├── python-services/           (Python - microservicios RAG)
│   ├── main.py                (FastAPI app, puerto 5001)
│   ├── requirements.txt
│   └── services/
│       ├── stt_service.py     (Whisper STT - openai-whisper)
│       ├── embedding_service.py (SentenceTransformer + ChromaDB)
│       ├── rag_service.py     (LangChain + Ollama)
│       └── chat_service.py    (Chat RAG)
│
└── deployment/
    └── docker/                (Dockerfiles y configuración)
        ├── docker-compose.yml
        ├── derby/Dockerfile
        ├── java-rest-service/Dockerfile
        ├── python-service/Dockerfile
        └── web-client/Dockerfile
```

**Separación de responsabilidades:**

| Módulo | Qué hace | Tecnologías | BD |
|--------|----------|-------------|-----|
| rest-service | API REST, transcodificación FFmpeg, coordinación | Jakarta EE, FFmpeg | Derby |
| web-client | UI, forms, video player | JSP/Servlets, dash.js | - |
| python-services | STT, embeddings, RAG, chat | Whisper, SentenceTransformer, Ollama | ChromaDB |

## Arquitectura general

```mermaid
graph TB
    subgraph Browser
        USER[Usuario]
        DASHJS[dash.js Player]
    end

    subgraph WebClient["Web Client (WAR)"]
        JSP[JSP Pages]
        SERVLET[Servlets]
        RC[RestClient]
    end

    subgraph RestService["REST Service (WAR)"]
        VIDEO_REST[VideoRestService]
        COURSE_REST[CourseRestService]
        TRANSCODE[TranscodingService<br/>FFmpeg]
        COURSE_PROC[CourseProcessingService<br/>Pipeline coordinator]
        DAO[DAOs]
        JWT[JwtFilter]
    end

    subgraph Python["Python Services"]
        STT[Whisper STT]
        RAG[RAG Service<br/>LangChain + Ollama]
    end

    subgraph Storage
        DERBY[(Derby DB)]
        CHROMA[(ChromaDB)]
        FILES[/tmp/vidstream/]
    end

    USER --> JSP
    DASHJS --> VIDEO_REST
    JSP --> SERVLET --> RC
    RC --> JWT --> VIDEO_REST
    RC --> JWT --> COURSE_REST

    VIDEO_REST --> TRANSCODE --> FILES
    VIDEO_REST --> DAO --> DERBY

    COURSE_REST --> COURSE_PROC
    COURSE_PROC --> STT
    COURSE_PROC --> RAG

    STT --> CHROMA
    RAG --> CHROMA
    RAG --> DERBY

    DAO --> DERBY

    style TRANSCODE fill:#e1ffe1
    style STT fill:#ffe1f5
    style RAG fill:#ffe1f5
    style CHROMA fill:#f5e1ff
```

## Deployment (Docker)

Arquitectura de contenedores, red y volúmenes:

```mermaid
graph TB
    subgraph DockerHost["Docker Host"]
        subgraph Network["vidstream-network (bridge)"]
            Derby["Derby Container<br/>eclipse-temurin:17-jre<br/>puerto 1527"]
            REST["REST Service<br/>eclipse-temurin:11-jdk + GlassFish<br/>puerto 8080"]
            Web["Web Client<br/>nginx:alpine<br/>puerto 80"]
            Py["Python Services<br/>python:3.9-slim<br/>puerto 5001"]
        end

        subgraph Volumes["Docker Volumes"]
            V1[("db-data<br/>(Derby database)")]
            V2[("video-uploads<br/>(Original videos)")]
            V3[("video-processed<br/>(DASH files)")]
            V4[("video-audio<br/>(Extracted audio)")]
            V5[("python-data<br/>(ChromaDB)")]
        end
    end

    Browser([Browser<br/>localhost:80]) -->|HTTP| Web
    Browser([Browser<br/>localhost:8080]) -->|HTTP| REST

    Web -->|proxy| REST
    Derby -->|persists| V1
    REST -->|mount rw| V2
    REST -->|mount rw| V3
    REST -->|mount rw| V4
    Py -->|mount ro| V3
    Py -->|mount rw| V5

    REST -->|HTTP :5001| Py
    REST -->|JDBC :1527| Derby

    style Derby fill:#e3f2fd
    style REST fill:#fff3e0
    style Web fill:#e8f5e9
    style Py fill:#f3e5f5
    style V1 fill:#e8f5e9
    style V2 fill:#fff9c4
    style V3 fill:#fce4ec
```

**Configuración de red:**
- Red: `vidstream-network` (driver bridge)
- DNS interno: containers pueden usar nombres (derby-db, rest-service, web-client, python-service)

**Mapeo de puertos:**
| Servicio | Puerto Host | Puerto Container | Uso |
|----------|-------------|------------------|-----|
| Derby | 1527 | 1527 | JDBC database |
| REST Service | 8080 | 8080 | REST API + GlassFish |
| Web Client | 80 | 80 | Web interface (nginx) |
| Python | 5001 | 5001 | RAG API |

**Volúmenes:**
- `db-data`: Base de datos Derby (usuarios, videos, courses, transcripts, notes)
- `video-uploads`: Videos originales subidos
- `video-processed`: Videos transcodificados en formato DASH (compartido REST ↔ Python)
- `video-audio`: Audio extraído de videos (MP3 16kHz para Whisper)
- `python-data`: ChromaDB embeddings (768-dim vectors)
- `python-models`: Modelos ML descargados (Whisper, SentenceTransformer)

**Dependencias:**
```
rest-service depends_on:
  - derby-db (service_healthy)
  - python-service (service_healthy)

web-client depends_on:
  - rest-service (service_started)
```

## Video Streaming con MPEG-DASH

### Conceptos MPEG-DASH

MPEG-DASH fragmenta el video en segmentos pequeños (chunks) y usa un manifest XML para describir las calidades disponibles. El cliente (dash.js) cambia dinámicamente entre calidades según bandwidth.

**Componentes:**

1. **MPD (Media Presentation Description)**: Manifest XML con:
   - Representaciones disponibles (360p, 720p, 1080p)
   - URLs de segmentos (templates)
   - Codecs, bitrates, resoluciones
   - Timeline

2. **Initialization Segments** (`.m4s`): Contienen moov atom MP4 (metadata de codecs)
   - `init-stream0.m4s` → video 360p
   - `init-stream1.m4s` → video 720p
   - `init-stream3.m4s` → audio 96k

3. **Media Segments**: Chunks de 4 segundos
   - `chunk-stream0-00001.m4s` → chunk 1 (0-4s) video 360p
   - `chunk-stream0-00002.m4s` → chunk 2 (4-8s) video 360p
   - Descarga secuencial según demanda

4. **Adaptation Sets**: Agrupan streams del mismo tipo
   - Set 0: video (3 calidades)
   - Set 1: audio (3 calidades)

### Estructura de archivos generados

Después de transcodificar un video, el directorio `/tmp/vidstream/videos/processed/{videoId}/` contiene:

```
processed/
└── {videoId}/
    ├── manifest.mpd                    # Manifest DASH principal
    ├── {filename}_360p.mp4             # Video MP4 a 640x360, 800kbps
    ├── {filename}_720p.mp4             # Video MP4 a 1280x720, 2500kbps
    ├── {filename}_1080p.mp4            # Video MP4 a 1920x1080, 5000kbps
    ├── thumbnail.jpg                   # Thumbnail extraído a los 5s
    ├── init-stream0.m4s                # Init segment (video 360p)
    ├── init-stream1.m4s                # Init segment (video 720p)
    ├── init-stream2.m4s                # Init segment (video 1080p)
    ├── init-stream3.m4s                # Init segment (audio 360p) [si hay audio]
    ├── init-stream4.m4s                # Init segment (audio 720p) [si hay audio]
    ├── init-stream5.m4s                # Init segment (audio 1080p) [si hay audio]
    ├── chunk-stream0-00001.m4s         # Segmento 1 video 360p (0-4s)
    ├── chunk-stream0-00002.m4s         # Segmento 2 video 360p (4-8s)
    ├── chunk-stream0-00003.m4s         # ...
    ├── chunk-stream1-00001.m4s         # Segmento 1 video 720p (0-4s)
    ├── chunk-stream1-00002.m4s         # Segmento 2 video 720p (4-8s)
    └── ...
```

**Ejemplo de manifest.mpd (simplificado):**

```xml
<?xml version="1.0"?>
<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" type="static" mediaPresentationDuration="PT1M30S">
  <Period>
    <BaseURL>http://localhost:8080/practica5-rest-service/resources/video/segment/5/</BaseURL>

    <!-- Adaptation Set 0: VIDEO -->
    <AdaptationSet id="0" contentType="video" mimeType="video/mp4" codecs="avc1.64001f">

      <!-- Representación 360p -->
      <Representation id="0" bandwidth="800000" width="640" height="360">
        <SegmentTemplate initialization="init-stream0.m4s"
                         media="chunk-stream0-$Number%05d$.m4s"
                         startNumber="1" duration="4" timescale="1"/>
      </Representation>

      <!-- Representación 720p -->
      <Representation id="1" bandwidth="2500000" width="1280" height="720">
        <SegmentTemplate initialization="init-stream1.m4s"
                         media="chunk-stream1-$Number%05d$.m4s"
                         startNumber="1" duration="4" timescale="1"/>
      </Representation>

      <!-- Representación 1080p -->
      <Representation id="2" bandwidth="5000000" width="1920" height="1080">
        <SegmentTemplate initialization="init-stream2.m4s"
                         media="chunk-stream2-$Number%05d$.m4s"
                         startNumber="1" duration="4" timescale="1"/>
      </Representation>
    </AdaptationSet>

    <!-- Adaptation Set 1: AUDIO -->
    <AdaptationSet id="1" contentType="audio" mimeType="audio/mp4" codecs="mp4a.40.2">
      <Representation id="3" bandwidth="96000">
        <SegmentTemplate initialization="init-stream3.m4s"
                         media="chunk-stream3-$Number%05d$.m4s"/>
      </Representation>
      <Representation id="4" bandwidth="128000">
        <SegmentTemplate initialization="init-stream4.m4s"
                         media="chunk-stream4-$Number%05d$.m4s"/>
      </Representation>
      <Representation id="5" bandwidth="192000">
        <SegmentTemplate initialization="init-stream5.m4s"
                         media="chunk-stream5-$Number%05d$.m4s"/>
      </Representation>
    </AdaptationSet>
  </Period>
</MPD>
```

### Transcodificación progresiva

La transcodificación es **progresiva** para reducir time-to-first-play:

1. 360p primero (video reproducible en ~30s para input de 10 min)
2. 720p segundo
3. 1080p al final

Estados en BD:
- `PROCESSING` → transcodificando 360p
- `PARTIAL_READY` → 360p listo, jugable
- `READY` → todas las calidades listas

Código en `TranscodingService.java` (ejecuta asíncrono en thread pool):

```java
public static void transcodeVideoAsync(int videoId, String inputPath, String outputDir) {
    executor.submit(() -> {
        VideoDAO.updateStatus(videoId, "PROCESSING");

        // Extraer duración real del video
        Integer duration = extractDuration(inputPath);
        VideoDAO.updateDuration(videoId, duration);

        // Generar thumbnail (frame a los 5 segundos)
        generateThumbnail(inputPath, outputDir, videoId);

        // Transcodificar 360p primero (prioritario)
        transcode360p(inputPath, outputDir, baseFilename);
        generatePartialDashManifest(outputDir, "360p");
        VideoDAO.updateStatus(videoId, "PARTIAL_READY"); // Playback available at 360p

        // Continuar con 720p
        transcode720p(inputPath, outputDir, baseFilename);
        generatePartialDashManifest(outputDir, "360p,720p");

        // Finalmente 1080p
        transcode1080p(inputPath, outputDir, baseFilename);
        generateDashManifest(outputDir, "360p,720p,1080p");
        VideoDAO.updateStatus(videoId, "READY");
    });
}
```

**Comandos FFmpeg utilizados (detallados):**

**1. Transcodificación a 360p:**

```bash
ffmpeg -i input.mp4 \
  -vf scale=640:360 \          # Escalar video a 640x360
  -c:v libx264 \               # Codec video: H.264
  -b:v 800k \                  # Bitrate video: 800 kbps
  -preset fast \               # Preset encoding (fast = menor CPU, menor compresión)
  -c:a aac \                   # Codec audio: AAC
  -b:a 96k \                   # Bitrate audio: 96 kbps
  -y \                         # Sobreescribir output
  output_360p.mp4
```

Parámetros:
- `-vf scale=640:360`: filtro redimensión
- `-preset fast`: balance CPU/compresión (rango: ultrafast...veryslow)
- `-c:v libx264`: H.264 baseline (compatible con todos los navegadores)
- `-c:a aac`: AAC-LC

**2. Transcodificación a 720p y 1080p:**

Similares a 360p pero con diferentes parámetros:

```bash
# 720p (2500k video, 128k audio)
ffmpeg -i input.mp4 -vf scale=1280:720 -c:v libx264 -b:v 2500k \
       -preset fast -c:a aac -b:a 128k -y output_720p.mp4

# 1080p (5000k video, 192k audio)
ffmpeg -i input.mp4 -vf scale=1920:1080 -c:v libx264 -b:v 5000k \
       -preset fast -c:a aac -b:a 192k -y output_1080p.mp4
```

**Bitrates elegidos:**
| Calidad | Resolución | Video Bitrate | Audio Bitrate | Bitrate Total | Uso típico |
|---------|-----------|---------------|---------------|---------------|------------|
| 360p    | 640x360   | 800 kbps      | 96 kbps       | ~896 kbps     | Móviles 3G, conexiones lentas |
| 720p    | 1280x720  | 2500 kbps     | 128 kbps      | ~2628 kbps    | Conexiones WiFi estándar |
| 1080p   | 1920x1080 | 5000 kbps     | 192 kbps      | ~5192 kbps    | Conexiones rápidas |

**3. Generación del manifest DASH:**

```bash
ffmpeg \
  # Inputs (3 videos transcodificados)
  -i output_360p.mp4 \
  -i output_720p.mp4 \
  -i output_1080p.mp4 \

  # Mapeo de streams de video (uno por cada input)
  -map 0:v -map 1:v -map 2:v \

  # Mapeo de streams de audio (si existen)
  -map 0:a? -map 1:a? -map 2:a? \

  # Configuración DASH
  -c copy \                        # No re-encodear, copiar streams
  -f dash \                        # Formato de salida: DASH
  -seg_duration 4 \                # Duración de cada segmento: 4 segundos
  -use_template 1 \                # Usar templates para nombrar segmentos
  -use_timeline 1 \                # Incluir timeline en MPD
  -adaptation_sets "id=0,streams=0,1,2 id=1,streams=3,4,5" \
  #                 ^^^^^^^^^^^^^^^ Video    ^^^^^^^^^^^ Audio
  #                 streams 0,1,2 = 360p,720p,1080p video
  #                 streams 3,4,5 = 360p,720p,1080p audio

  manifest.mpd
```

Parámetros DASH:

- `-seg_duration 4`: segmentos de 4s
  - Menor = ABR más rápido, más overhead HTTP
  - Mayor = menos overhead, ABR más lento
  - 4s es estándar

- `-use_template 1`: nombres con template
  - Sin: `chunk1.m4s, chunk2.m4s...` (MPD grande)
  - Con: `chunk-stream0-$Number%05d$.m4s` (MPD compacto)

- `-use_timeline 1`: incluye `<SegmentTimeline>`
  - Duración variable de segmentos
  - Sync precisa audio/video

- `-adaptation_sets "id=0,streams=0,1,2 id=1,streams=3,4,5"`:
  - Set 0: streams 0,1,2 (video 360p/720p/1080p)
  - Set 1: streams 3,4,5 (audio 96k/128k/192k)
  - Player puede switchear dentro del mismo set

**Output generado:**
```
manifest.mpd                  # Manifest XML principal
init-stream0.m4s             # Initialization segment video 360p
init-stream1.m4s             # Initialization segment video 720p
init-stream2.m4s             # Initialization segment video 1080p
init-stream3.m4s             # Initialization segment audio 360p
init-stream4.m4s             # Initialization segment audio 720p
init-stream5.m4s             # Initialization segment audio 1080p
chunk-stream0-00001.m4s      # Chunk 1 (0-4s) video 360p
chunk-stream0-00002.m4s      # Chunk 2 (4-8s) video 360p
chunk-stream1-00001.m4s      # Chunk 1 (0-4s) video 720p
...
```

**4. Extracción de duración (para metadata):**

```bash
ffprobe -v error \
  -show_entries format=duration \   # Extraer campo duración
  -of default=noprint_wrappers=1:nokey=1 \  # Output: valor numérico directo
  input.mp4
# Output: 125.5 (segundos)
```

**5. Generación de thumbnail:**

```bash
ffmpeg -i input.mp4 \
  -ss 00:00:05 \              # Seek a 5 segundos (posicionar antes de decodificar)
  -vframes 1 \                # Extraer solo 1 frame
  -vf scale=640:-1 \          # Escalar a 640px ancho, altura automática (mantener aspect ratio)
  -q:v 2 \                    # Calidad JPEG (escala 1-31, valor 2 = alta calidad)
  -y \
  thumbnail.jpg
```

Notas sobre `-ss`:
- Antes de `-i`: input seeking (rápido, menos preciso)
- Después de `-i`: output seeking (preciso, lento)
- Usamos antes de `-i` porque un frame aproximado es suficiente

### Endpoints de streaming

```java
// GET /video/stream/{id} - Devuelve manifest.mpd
@GET
@Path("/stream/{id}")
@Produces("application/dash+xml")
public Response streamVideo(@PathParam("id") int id) {
    Video video = VideoDAO.getVideoById(id);

    if (!"READY".equals(video.status)) {
        return Response.status(404).entity("Video aún procesando").build();
    }

    // Leer manifest.mpd y añadir BaseURL para que dash.js sepa dónde buscar los segmentos
    String manifest = Files.readString(Path.of(video.processedPath + "/manifest.mpd"));
    String baseUrl = buildBaseUrl(request) + "/resources/video/segment/" + id + "/";

    manifest = manifest.replaceFirst("(<Period[^>]*>)",
                                     "$1\n    <BaseURL>" + baseUrl + "</BaseURL>");

    return Response.ok(manifest).type("application/dash+xml").build();
}

// GET /video/segment/{id}/{filename} - Devuelve segmentos .m4s
@GET
@Path("/segment/{id}/{filename}")
public Response getSegment(@PathParam("id") int id, @PathParam("filename") String filename) {
    Video video = VideoDAO.getVideoById(id);
    String segmentPath = video.processedPath + "/" + filename;
    File segmentFile = new File(segmentPath);

    String mimeType = filename.endsWith(".m4s") ? "video/iso.segment" : "application/octet-stream";

    return Response.ok(segmentFile).type(mimeType).build();
}
```

### Player (dash.js)

**Integración básica:**

```jsp
<!-- player.jsp -->
<video id="videoPlayer" controls width="1280" height="720"></video>

<script src="https://cdn.dashjs.org/latest/dash.all.min.js"></script>
<script>
    var url = "<%= request.getContextPath() %>/resources/video/stream/<%= videoId %>";
    var player = dashjs.MediaPlayer().create();
    player.initialize(document.querySelector("#videoPlayer"), url, true);
</script>
```

**Flujo de reproducción DASH:**

```mermaid
sequenceDiagram
    participant Browser
    participant Player as dash.js
    participant Server as VideoRestService
    participant Storage as /tmp/vidstream

    Note over Browser,Player: 1. Inicialización
    Browser->>Player: initialize(videoElement, manifestUrl)
    Player->>Server: GET /video/stream/5
    Server->>Storage: read manifest.mpd
    Storage-->>Server: manifest.mpd
    Server-->>Player: MPD XML

    Note over Player: 2. Parse MPD
    Note over Player: Extrae: 360p/720p/1080p<br/>Bitrates, codecs, URLs

    Note over Player: 3. ABR inicial
    Note over Player: Estima bandwidth<br/>Elige 360p (seguro)

    Note over Browser,Storage: 4. Descarga init segments
    Player->>Server: GET /segment/5/init-stream0.m4s
    Server->>Storage: read init-stream0.m4s
    Storage-->>Player: init (video 360p)
    Player->>Server: GET /segment/5/init-stream3.m4s
    Server->>Storage: read init-stream3.m4s
    Storage-->>Player: init (audio 96k)

    Note over Browser,Storage: 5. Streaming (chunks cada 4s)
    loop Cada chunk
        Player->>Server: GET /segment/5/chunk-stream0-00001.m4s
        Server->>Storage: read chunk
        Storage-->>Player: 400 KB (0-4s video)
        Player->>Server: GET /segment/5/chunk-stream3-00001.m4s
        Storage-->>Player: 48 KB (0-4s audio)

        Note over Player: Decode + append to buffer
        Note over Browser: Play video

        Note over Player: 6. ABR decision
        Note over Player: Mide: bandwidth, buffer, drops
        alt Bandwidth alto + buffer OK
            Note over Player: Switch UP → 720p
            Player->>Server: GET /segment/5/init-stream1.m4s
            Storage-->>Player: init (video 720p)
        else Bandwidth bajo + buffer crítico
            Note over Player: Switch DOWN → 360p
        else Buffer OK
            Note over Player: Mantener calidad
        end
    end

    Note over Player: 7. Buffer management
    Note over Player: Target: 10-20s buffered<br/>Ajusta download rate
```

**Descripción por fase:**

**1-2. Carga y parsing del MPD:**
```
GET /resources/video/stream/5 → manifest.mpd (1 KB)
```
El player extrae: 3 calidades video (360p/720p/1080p), 3 calidades audio, bitrates, codecs.

**3. Selección inicial (ABR):**
Descarga un chunk de prueba, mide tiempo. Si tarda mucho → empieza con 360p.

**4. Initialization segments:**
```
GET /video/segment/5/init-stream0.m4s    # 800 B, solo una vez
GET /video/segment/5/init-stream3.m4s    # 300 B, solo una vez
```
Contienen moov atom MP4 (metadata de codecs). Sin esto el navegador no puede decodificar.

**5. Media segments (bucle):**
```
GET /chunk-stream0-00001.m4s  # 400 KB (4s de video 360p)
GET /chunk-stream3-00001.m4s  # 48 KB (4s de audio 96k)
GET /chunk-stream0-00002.m4s  # siguiente chunk...
```
Descarga 2-3 chunks por adelantado. Buffer típico: 10-20 segundos.

**6. Decisiones ABR (cada chunk):**

Switch up (360p → 720p):
```
t=20s: BW=3.5 Mbps, buffer=15s → cambiar a 720p
GET /init-stream1.m4s
GET /chunk-stream1-00006.m4s  # 1.2 MB (chunk 6 en 720p)
```

Switch down (720p → 360p):
```
t=45s: BW=1.0 Mbps, buffer=3s (crítico) → bajar a 360p
GET /chunk-stream0-00012.m4s  # chunk 12 en 360p
```

**7. Buffer management:**
- buffer < 5s: descarga agresiva
- buffer > 20s: descarga pausada
- Target: 10-20s

**Configuración del player:**

```javascript
player.updateSettings({
    streaming: {
        abr: {
            autoSwitchBitrate: { video: true, audio: true },
            initialBitrate: { video: 800 }  // Empieza con 360p
        },
        buffer: {
            fastSwitchEnabled: true,
            bufferToKeep: 10,
            bufferPruningInterval: 30
        }
    }
});
```

**Eventos:**

```javascript
player.on(dashjs.MediaPlayer.events.MANIFEST_LOADED, function(e) {
    // MPD parseado disponible en e.data
});

player.on(dashjs.MediaPlayer.events.QUALITY_CHANGE_RENDERED, function(e) {
    // e.newQuality = 0 (360p), 1 (720p), 2 (1080p)
    // e.mediaType = 'video' o 'audio'
});

// Métricas cada segundo
setInterval(() => {
    const quality = player.getQualityFor('video');
    const buffer = player.getDashMetrics().getCurrentBufferLevel('video');
    const bitrate = player.getBitrateInfoListFor('video')[quality].bitrate;
}, 1000);
```

**Cambio manual de calidad (player.jsp:304-334):**

Usa "hard reload" porque `setQualityFor()` no funciona bien en dash.js:

```javascript
videoQualitySelect.addEventListener('change', function() {
    lastTime = videoElement.currentTime;
    lastWasPaused = videoElement.paused;

    if (this.value === 'auto') {
        forcedVideoRepId = null;
    } else {
        forcedVideoRepId = availableVideoQualities[this.value].id;
    }

    setupPlayer();  // Reset + nueva inicialización
});
```

Proceso:
1. Guarda `currentTime` y `paused`
2. `player.reset()`
3. Nuevo player con `autoSwitchBitrate: false` si hay calidad forzada
4. `setRepresentationForTypeById(type, id)`
5. Restaura posición y estado

**HTTP requests típicos durante reproducción:**

```
# Inicio
GET /video/stream/5                           → manifest.mpd (1 KB)

# Initialization segments (solo una vez)
GET /video/segment/5/init-stream0.m4s         → 800 bytes
GET /video/segment/5/init-stream3.m4s         → 300 bytes

# Media segments (cada 4s, en 360p)
GET /video/segment/5/chunk-stream0-00001.m4s  → 400 KB (0-4s)
GET /video/segment/5/chunk-stream3-00001.m4s  → 48 KB
GET /video/segment/5/chunk-stream0-00002.m4s  → 400 KB (4-8s)
GET /video/segment/5/chunk-stream3-00002.m4s  → 48 KB

# Switch a 720p en chunk 5
GET /video/segment/5/init-stream1.m4s         → 800 bytes (init 720p)
GET /video/segment/5/chunk-stream1-00005.m4s  → 1.2 MB (16-20s en 720p)
GET /video/segment/5/chunk-stream4-00005.m4s  → 64 KB

# Continúa en 720p
GET /video/segment/5/chunk-stream1-00006.m4s  → 1.2 MB
GET /video/segment/5/chunk-stream4-00006.m4s  → 64 KB
...
```

**Ventajas DASH:**
- Streaming adaptativo automático
- HTTP puro (vs RTMP que requiere servidor especial)
- Cacheable en CDN
- Cliente elige calidad sin re-encoding

**Desventajas:**
- Latencia 3-10s (vs WebRTC ~100ms)
- Overhead HTTP (muchos requests pequeños)
- Fragmentación del storage

## Pipeline de procesamiento de cursos (RAG)

Pipeline completo (ejecuta en `CourseProcessingService`):

```mermaid
sequenceDiagram
    participant Java as CourseProcessingService
    participant FFmpeg
    participant Python as Python Services
    participant Whisper
    participant STrans as SentenceTransformer
    participant Chroma as ChromaDB
    participant Ollama as Ollama (qwen2.5:7b)
    participant Derby

    Note over Java: POST /course/{id}/process
    Java->>FFmpeg: ffmpeg -i video.mp4 -vn audio.mp3
    FFmpeg-->>Java: audio.mp3

    Java->>Python: POST /api/stt/transcribe (multipart)
    Python->>Whisper: transcribe(audio.mp3)
    Whisper-->>Python: { text, segments[], language }
    Python-->>Java: transcript JSON

    Java->>Java: chunk_text(transcript, 500 chars)
    Note over Java: Split by sentences<br/>Max 500 chars/chunk

    Java->>Python: POST /api/embedding/create<br/>{ course_id, chunks[] }
    Python->>STrans: encode(texts[])
    STrans-->>Python: embeddings[] (768-dim)
    Python->>Chroma: collection.add(docs, embeddings)
    Chroma-->>Python: { success, chunks_added }
    Python-->>Java: { success: true }

    loop Para cada idioma (en, es, ca)
        Java->>Python: POST /api/rag/generate_notes<br/>{ course_id, language }
        Python->>Python: query_emb = encode("Summarize key concepts...")
        Python->>Chroma: query(query_embeddings=[emb], n=30)
        Chroma-->>Python: top 30 chunks
        Python->>Ollama: invoke(prompt + context)
        Ollama-->>Python: notas (string)
        Python-->>Java: { success, notes, language }
    end

    Java->>Derby: INSERT INTO course_notes<br/>(course_id, notes_en, notes_es, notes_ca)
    Derby-->>Java: OK

    Java-->>Java: updateStatus("READY")
```

**Desglose técnico:**

**1. Extracción de audio (CourseProcessingService.java):**

```bash
ffmpeg -i video.mp4 -vn -acodec libmp3lame -ar 16000 -y audio.mp3
```

- `-vn`: sin stream de video
- `-ar 16000`: 16kHz sample rate (óptimo para Whisper)
- `-acodec libmp3lame`: MP3 codec

**2. Transcripción (multipart HTTP → Python):**

Java construye multipart/form-data manualmente:

```java
private static String transcribeAudio(String audioPath, String language) throws Exception {
    File audioFile = new File(audioPath);

    HttpURLConnection conn = (HttpURLConnection) new URL(
        PYTHON_SERVICE_URL + "/api/stt/transcribe?language=" + language
    ).openConnection();

    conn.setRequestMethod("POST");
    conn.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + boundary);
    conn.setDoOutput(true);

    // Construir multipart form-data manualmente
    try (OutputStream os = conn.getOutputStream();
         FileInputStream fis = new FileInputStream(audioFile)) {

        // Headers del multipart
        writer.append("--" + boundary + "\r\n");
        writer.append("Content-Disposition: form-data; name=\"audio_file\"; filename=\"" +
                      audioFile.getName() + "\"\r\n");
        writer.append("Content-Type: audio/mpeg\r\n\r\n");
        writer.flush();

        // Stream del audio
        byte[] buffer = new byte[4096];
        int bytesRead;
        while ((bytesRead = fis.read(buffer)) != -1) {
            os.write(buffer, 0, bytesRead);
        }

        writer.append("\r\n--" + boundary + "--\r\n");
        writer.flush();
    }

    String jsonResponse = readResponse(conn);
    TranscriptDAO.insertTranscript(courseId, jsonResponse, language);

    return jsonResponse;
}
```

Python (stt_service.py - usa `openai-whisper`):

```python
import whisper
from langdetect import detect

def transcribe(audio_path, language="auto", course_subject=None):
    # Modelo adaptativo: medium (EN/ES), large (CA)
    if language in ["en", "es"]:
        model_size = "medium"
    elif language == "ca":
        model_size = "large"
    else:
        model_size = "large"

    model = whisper.load_model(model_size)
    
    # Transcribir con detección automática de idioma
    result = model.transcribe(audio_path, language=language if language != "auto" else None)
    
    # Detectar idioma por segmento para contenido multilingüe
    segments_list = []
    for i, segment in enumerate(result["segments"]):
        segment_dict = {
            'id': i,
            'start': segment['start'],
            'end': segment['end'],
            'text': segment['text'],
            'detected_lang': detect(segment['text'])  # langdetect por segmento
        }
        segments_list.append(segment_dict)

    return {
        "text": result["text"],
        "segments": segments_list,
        "language": result["language"]
    }
```

**Especificaciones openai-whisper:**
- Implementación oficial OpenAI (openai-whisper==20231117)
- Soporte 99 idiomas incluyendo EN/ES/CA
- Requisitos memoria: ~2-3GB RAM (medium), ~4-5GB RAM (large)
- Ejecución CPU (PyTorch), aceleración GPU opcional

**3. Chunking (Java lado):**

```java
private static List<String> createChunks(String transcriptJson, String pdfText) {
    List<String> chunks = new ArrayList<>();

    // Extraer texto del JSON de Whisper
    String transcriptText = extractTextFromTranscript(transcriptJson);
    if (transcriptText != null) {
        chunks.addAll(chunkText(transcriptText));
    }

    // Si hay PDF, también lo chunkea
    if (pdfText != null) {
        chunks.addAll(chunkText(pdfText));
    }

    return chunks;
}

private static List<String> chunkText(String text) {
    String[] sentences = text.split("\\. ");
    StringBuilder current = new StringBuilder();
    List<String> chunks = new ArrayList<>();

    for (String sentence : sentences) {
        if (current.length() + sentence.length() > 500 && current.length() > 0) {
            chunks.add(current.toString());
            current = new StringBuilder();
        }
        current.append(sentence).append(". ");
    }
    if (current.length() > 0) chunks.add(current.toString());
    return chunks;
}
```

Estrategia: split por punto, acumula hasta 500 chars.

**4. Embeddings (SentenceTransformer):**

```java
private static void createEmbeddings(int courseId, List<String> chunks) throws Exception {
    // Construir JSON array de chunks
    StringBuilder json = new StringBuilder("[");
    for (int i = 0; i < chunks.size(); i++) {
        json.append("{\"text\":\"").append(escapeJson(chunks.get(i))).append("\"")
            .append(",\"metadata\":{\"lang\":\"en\",\"chunk_id\":").append(i).append("}}");
        if (i < chunks.size() - 1) json.append(",");
    }
    json.append("]");

    String body = "{\"course_id\":" + courseId + ",\"chunks\":" + json + "}";
    callPythonService("/api/embedding/create", body);
}
```

Python (embedding_service.py):

```python
def create_embeddings(course_id, chunks):
    model = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')
    texts = [chunk['text'] for chunk in chunks]

    embeddings = model.encode(texts)  # → numpy array (N, 768)

    collection = chroma_client.get_or_create_collection(f"course_{course_id}_mixed")
    collection.add(
        documents=texts,
        embeddings=embeddings.tolist(),
        metadatas=[chunk.get('metadata', {}) for chunk in chunks],
        ids=[f"chunk_{i:04d}" for i in range(len(texts))]
    )
    return { "success": True, "chunks_added": len(texts) }
```

Modelo: `paraphrase-multilingual-mpnet-base-v2` (768-dim, soporta EN/ES/CA).

**5. Generación de notas (Ollama qwen2.5:7b):**

```java
private static void generateAllNotes(int courseId) throws Exception {
    String notesEn = null;
    String notesEs = null;
    String notesCa = null;

    // Generar notas en cada idioma
    for (String lang : new String[]{"en", "es", "ca"}) {
        String body = "{\"course_id\":" + courseId +
                     ",\"language\":\"" + lang + "\"" +
                     ",\"include_sources\":true}";

        String response = callPythonService("/api/rag/generate_notes", body);
        String notes = extractNotesFromResponse(response);

        switch (lang) {
            case "en" -> notesEn = notes;
            case "es" -> notesEs = notes;
            case "ca" -> notesCa = notes;
        }
    }

    // Guardar en Derby
    CourseNotesDAO.insertNotes(courseId, notesEn, notesEs, notesCa);
}
```

Python (rag_service.py):

```python
def generate_notes(course_id, language):
    collection = chroma_client.get_collection(f"course_{course_id}_mixed")

    # Query semántica (no vacía)
    query = get_summary_query(language)  # "Summarize all key concepts..."
    query_embedding = embedding_model.encode([query])[0].tolist()

    results = collection.query(query_embeddings=[query_embedding], n_results=30)
    context = "\n\n".join(results['documents'][0])

    prompt = get_notes_prompt(language, context, include_sources=True)
    # Prompt estructurado con secciones: Key Concepts, Formulas, Examples, Summary

    notes = llm.invoke(prompt)  # LangChain Ollama, retorna string directamente

    return { "success": True, "notes": notes, "language": language }
```

- Modelo: Ollama qwen2.5:7b (7B parámetros, local)
- Query inteligente según idioma (no query vacía)
- n_results=30 (no 20)

## Chat RAG

Arquitectura del chat:

```mermaid
sequenceDiagram
    participant User
    participant Java as CourseRestService
    participant Python as ChatService
    participant STrans as SentenceTransformer
    participant Chroma as ChromaDB
    participant Ollama as qwen2.5:7b

    User->>Java: POST /course/5/chat<br/>{ question, language }
    Java->>Python: POST /api/chat<br/>{ course_id, question, language }

    Python->>STrans: encode(question)
    STrans-->>Python: query_embedding (768-dim)

    Python->>Chroma: query(embedding, n=5)
    Chroma-->>Python: top 5 chunks relevantes

    Python->>Python: build_prompt(question, chunks)
    Note over Python: Prompt: "Answer based on:\n[chunks]\n\nQ: {question}"

    Python->>Ollama: generate(prompt, lang={language})
    Ollama-->>Python: respuesta generada

    Python-->>Java: { success, answer, sources }
    Java-->>User: respuesta JSON
```

Código Java:

```java
@POST
@Path("/{id}/chat")
public Response chat(@PathParam("id") int courseId,
                    @FormParam("question") String question,
                    @FormParam("language") String language) {

    String body = String.format(
        "{\"course_id\":%d,\"question\":\"%s\",\"language\":\"%s\"}",
        courseId, escapeJson(question), language
    );

    String response = callPythonService("/api/chat", body);
    return Response.ok(response).build();
}
```

Python (chat_service.py):

```python
def chat(course_id, question, language=None):
    # 1. Auto-detectar idioma si no se especifica
    if language is None:
        language = detect(question)  # langdetect library

    # 2. Embed pregunta
    query_embedding = embedding_model.encode([question])[0].tolist()

    # 3. Búsqueda semántica
    collection = chroma_client.get_collection(f"course_{course_id}_mixed")
    results = collection.query(query_embeddings=[query_embedding], n_results=5)

    # 4. Construir prompt según idioma detectado
    context = "\n\n".join(results['documents'][0])
    prompt = get_chat_prompt(language, context, question)
    # Prompt con instrucciones en idioma target + tono educativo

    # 5. Generar respuesta
    answer = llm.invoke(prompt)  # LangChain Ollama, retorna string

    return {
        "success": True,
        "answer": answer,
        "question_lang": language,
        "sources": results['metadatas'][0],
        "retrieved_langs": [meta.get('lang') for meta in results['metadatas'][0]]
    }
```

**Características del sistema de chat:**
- Auto-detección de idioma mediante `langdetect`
- Búsqueda cross-lingual: query EN → chunks ES/CA
- Tracking de idiomas recuperados del corpus para trazabilidad

Frontend (chat.jsp):

```javascript
async function sendMessage() {
    const question = document.getElementById('questionInput').value.trim();
    if (!question) return;

    const response = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/x-www-form-urlencoded'},
        body: `courseId=${courseId}&question=${encodeURIComponent(question)}&language=${currentLanguage}`
    });

    const data = await response.json();
    if (data.success) {
        appendMessage('assistant', data.answer, data.sources);
    }
}
```

## Modelo de datos (Derby)

```sql
-- Usuarios
CREATE TABLE usuarios (
    id_usuario VARCHAR(256) PRIMARY KEY,
    password VARCHAR(256)
);

-- Videos
CREATE TABLE videos (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title VARCHAR(256) NOT NULL,
    description VARCHAR(1024),
    uploader VARCHAR(256) NOT NULL,
    upload_date VARCHAR(10),
    duration INT,
    original_filename VARCHAR(512),
    file_path VARCHAR(1024),
    processed_path VARCHAR(1024),
    status VARCHAR(50) DEFAULT 'UPLOADING',  -- UPLOADING, PROCESSING, PARTIAL_READY, READY, ERROR
    views INT DEFAULT 0,
    FOREIGN KEY (uploader) REFERENCES usuarios(id_usuario)
);

-- Cursos
CREATE TABLE courses (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    primary_language VARCHAR(10) DEFAULT 'en',
    detected_languages VARCHAR(256),
    video_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'CREATED',  -- CREATED, PROCESSING, READY, ERROR
    FOREIGN KEY (video_id) REFERENCES videos(id)
);

-- Transcripciones (resultado de Whisper)
CREATE TABLE transcripts (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course_id INT NOT NULL,
    transcript_text CLOB,
    transcript_json CLOB,  -- JSON completo de Whisper con segments y timestamps
    language VARCHAR(10),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- Notas multilingües (generadas por RAG)
CREATE TABLE course_notes (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    course_id INT NOT NULL UNIQUE,
    notes_en CLOB,
    notes_es CLOB,
    notes_ca CLOB,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);
```

**Diagrama ER:**

```mermaid
erDiagram
    usuarios ||--o{ videos : uploads
    videos ||--o| courses : "associated with"
    courses ||--o{ transcripts : has
    courses ||--|| course_notes : has

    usuarios {
        varchar id_usuario PK
        varchar password
    }

    videos {
        int id PK
        varchar title
        varchar description
        varchar uploader FK
        varchar upload_date
        int duration
        varchar original_filename
        varchar file_path
        varchar processed_path
        varchar status
        int views
    }

    courses {
        int id PK
        varchar title
        varchar primary_language
        varchar detected_languages
        int video_id FK
        timestamp created_at
        varchar status
    }

    transcripts {
        int id PK
        int course_id FK
        clob transcript_text
        clob transcript_json
        varchar language
        timestamp created_at
    }

    course_notes {
        int id PK
        int course_id FK "UNIQUE"
        clob notes_en
        clob notes_es
        clob notes_ca
        timestamp generated_at
    }
```

**Relaciones:**
- 1 usuario → N videos (1:N)
- 1 video → 0..1 curso (1:0..1)
- 1 curso → 0..N transcripts (1:N)
- 1 curso → 0..1 notas (1:0..1, UNIQUE constraint)

**Estados válidos:**
- Video: `UPLOADING`, `PROCESSING`, `PARTIAL_READY`, `READY`, `ERROR`
- Course: `CREATED`, `PROCESSING`, `READY`, `ERROR`

**Inicialización automática:**

```java
@WebListener
public class DatabaseInitializer implements ServletContextListener {
    @Override
    public void contextInitialized(ServletContextEvent sce) {
        if (!tablesExist()) {
            initializeDatabase();
            UserDAO.insertUser("hongda", "12345");
            UserDAO.insertUser("songhe", "23456");
        }
    }
}
```

## State Machines

### Video Processing Lifecycle

Estados del proceso asíncrono de transcodificación:

```mermaid
stateDiagram-v2
    [*] --> UPLOADING: Usuario sube video

    UPLOADING --> PROCESSING: TranscodingService.transcode()

    state PROCESSING {
        [*] --> ExtractDuration
        ExtractDuration --> GenerateThumbnail: ffprobe
        GenerateThumbnail --> Transcode360p: ffmpeg (5s)
        Transcode360p --> PartialManifest360: ffmpeg DASH
        PartialManifest360 --> [*]: status=PARTIAL_READY
    }

    PROCESSING --> PARTIAL_READY: 360p disponible

    state PARTIAL_READY {
        [*] --> Transcode720p
        Transcode720p --> PartialManifest720: ffmpeg
        PartialManifest720 --> Transcode1080p
        Transcode1080p --> FullManifest: 3 calidades
        FullManifest --> [*]: status=READY
    }

    PARTIAL_READY --> READY: Todas las calidades OK

    PROCESSING --> ERROR: FFmpeg fail
    PARTIAL_READY --> ERROR: FFmpeg fail
    ERROR --> PROCESSING: Retry transcode

    READY --> [*]: Video consumible

    note right of PARTIAL_READY
        Usuario YA puede ver el video
        en 360p mientras procesa
        720p y 1080p
    end note
```

**Tiempos aproximados (video 10 min):**
- UPLOADING → PROCESSING: instantáneo
- PROCESSING → PARTIAL_READY: ~2-3 min (360p)
- PARTIAL_READY → READY: ~8-12 min (720p + 1080p)

### Course RAG Pipeline Lifecycle

Estados del pipeline de procesamiento RAG:

```mermaid
stateDiagram-v2
    [*] --> CREATED: POST /course/create

    CREATED --> PROCESSING: POST /course/{id}/process

    state PROCESSING {
        [*] --> ExtractAudio
        ExtractAudio --> Transcribe: ffmpeg -vn -ar 16000
        Transcribe --> Chunk: Whisper STT
        Chunk --> Embed: Split 500 chars
        Embed --> GenerateNotes: SentenceTransformer

        state GenerateNotes {
            [*] --> QueryChroma
            QueryChroma --> GenEN: Ollama prompt (EN)
            GenEN --> GenES: n_results=30
            GenES --> GenCA: qwen2.5:7b
            GenCA --> SaveDB: CourseNotesDAO
            SaveDB --> [*]
        }

        GenerateNotes --> [*]: 3 idiomas guardados
    }

    PROCESSING --> READY: Pipeline completo
    PROCESSING --> ERROR: Python service fail

    ERROR --> PROCESSING: Retry

    READY --> READY: Chat disponible
    READY --> [*]

    note right of PROCESSING
        Pasos async:
        1. Audio extraction (30s)
        2. Whisper STT (2-5 min)
        3. Chunking (1s)
        4. Embeddings (10-30s)
        5. Notes gen x3 (1-2 min)
        Total: ~4-8 min
    end note
```

**Endpoints por estado:**
- `CREATED`: Curso existe, no procesado
- `PROCESSING`: Pipeline ejecutándose (no bloquea UI)
- `READY`: Chat y notas disponibles
- `ERROR`: Reintentable vía `/process`

**Transiciones críticas:**
- `CREATED → PROCESSING`: require video asociado + video.status=READY
- `PROCESSING → READY`: require notas EN/ES/CA guardadas en Derby
- `READY`: habilita endpoints `/chat` y `/notes/{lang}`

## Endpoints REST

### AuthRestService (`/auth/*`)

| Endpoint | Método | JWT | Descripción |
|----------|--------|-----|-------------|
| `/login` | POST | No | Login, retorna JWT token |
| `/registerUser` | POST | No | Registra usuario |

### VideoRestService (`/video/*`)

| Endpoint | Método | JWT | Descripción |
|----------|--------|-----|-------------|
| `/register` | POST | Sí | Registra video + inicia transcodificación |
| `/modify` | POST | Sí | Modifica título/descripción |
| `/delete` | POST | Sí | Elimina video |
| `/search/{id}` | GET | Sí | Busca por ID |
| `/searchTitle/{title}` | GET | Sí | Busca por título (LIKE) |
| `/list` | GET | Sí | Lista todos |
| `/status/{id}` | GET | Sí | Estado de transcodificación |
| `/updateStatus` | POST | Sí | Actualiza status + retry transcoding |
| `/stream/{id}` | GET | Sí | Manifest DASH (MPD) |
| `/segment/{id}/{filename}` | GET | Sí | Segmento .m4s |
| `/thumbnail/{id}` | GET | Sí | Thumbnail JPG |
| `/incrementViews/{id}` | POST | Sí | +1 al contador de vistas |

### CourseRestService (`/course/*`)

| Endpoint | Método | JWT | Descripción |
|----------|--------|-----|-------------|
| `/create` | POST | Sí | Crea curso asociado a video |
| `/{id}` | GET | Sí | Obtiene curso |
| `/list` | GET | Sí | Lista cursos |
| `/{id}/notes?lang=en/es/ca` | GET | Sí | Obtiene notas en idioma específico |
| `/{id}/generate-notes` | POST | Sí | Regenera notas en un idioma |
| `/{id}/process` | POST | Sí | Inicia pipeline de procesamiento |
| `/{id}/chat` | POST | Sí | Chat RAG |
| `/{id}/search?q=...&n=5` | GET | Sí | Búsqueda semántica |
| `/{id}` | DELETE | Sí | Elimina curso |

## Tecnologías

**Backend Java:**
- Jakarta EE 9.1
- JAX-RS (Jersey 3.0.4)
- Apache Derby 10.16.1.1
- Apache PDFBox 2.0.27
- JWT (implementación manual)
- FFmpeg 5.0+

**Frontend:**
- JSP 3.0
- Jakarta Servlets 5.0
- dash.js 4.7+
- CSS3 + vanilla JS

**Python (python-services/):**
- FastAPI 0.104.1
- Uvicorn 0.24.0
- OpenAI Whisper 20231117
- Sentence Transformers 2.2.2 (paraphrase-multilingual-mpnet-base-v2)
- ChromaDB 0.4.18
- LangChain 0.0.350
- LangChain Community (Ollama wrapper)
- Ollama qwen2.5:7b (local LLM, 7B params)
- langdetect 1.0.9
- PyTorch 2.1.0
- Torchaudio 2.1.0

**Infraestructura:**
- GlassFish 6.2.5
- Derby Network Server
- ChromaDB (puede ser in-memory o persistente)

## Setup

### Opción A: Docker Compose

**Requisito previo:** Docker Compose requiere Ollama corriendo externamente (no incluido en docker-compose.yml). Para funcionalidad RAG, es necesario tener Ollama instalado localmente con el modelo `qwen2.5:7b`.

**Prerequisitos:**
- Docker + Docker Compose
- Maven 3.8+
- Java 11+
- Ollama instalado localmente (para RAG)

**Pasos:**

```bash
# 1. Asegurar Ollama está corriendo (requerido para RAG)
ollama serve
ollama pull qwen2.5:7b  # Si no está descargado

# 2. Compilar Maven
cd practica5
mvn clean package

# 3. Construir e iniciar servicios Docker
cd deployment/docker
docker-compose up --build -d

# Ver logs
docker-compose logs -f
```

**Servicios disponibles:**
- Web Client: http://localhost/ (puerto 80)
- REST API: http://localhost:8080/practica5-rest-service/resources/
- Python API: http://localhost:5001/

**Comandos útiles:**

```bash
docker-compose down                    # Parar servicios
docker-compose logs -f                 # Ver logs de todos
docker-compose logs -f rest-service    # Solo logs de REST service
docker-compose logs -f python-service  # Solo logs de Python
docker-compose down -v                 # Limpiar todo (containers + volumes)
docker-compose exec rest-service bash  # Entrar al container
```

**Volúmenes persistentes:**
- `db-data`: Base de datos Derby
- `video-uploads`: Videos originales subidos
- `video-processed`: Videos transcodificados (DASH)
- `video-audio`: Audio extraído para transcripción
- `python-data`: ChromaDB vector database
- `python-models`: Modelos descargados (Whisper, SentenceTransformer)

**Limitaciones configuración Docker Compose:**
- Python services requiere conectividad con Ollama en host (puerto 11434)
- Funcionalidad RAG y chat depende de disponibilidad de servicio Ollama externo
- Para desarrollo activo se recomienda configuración manual (Opción B)

### Opción B: Setup manual (recomendado para desarrollo)

**Prerequisitos:**
- Java 11+, Maven 3.8+, FFmpeg 5.0+, Python 3.9+

**1. Derby Database:**

```bash
./glassfish6/bin/asadmin start-database
lsof -i :1527  # Verificar
```

**2. Compilar y desplegar:**

```bash
cd practica5
mvn clean package

./glassfish6/bin/asadmin start-domain
./glassfish6/bin/asadmin deploy --force rest-service/target/practica5-rest-service.war
./glassfish6/bin/asadmin deploy --force web-client/target/practica5-web-client.war
```

**3. Microservicios Python:**

```bash
cd python-services
pip install -r requirements.txt

# Asegurar que Ollama está corriendo (para RAG)
ollama serve
ollama pull qwen2.5:7b  # Si no está descargado

# Iniciar servicio
python main.py
# O con uvicorn:
uvicorn main:app --host 0.0.0.0 --port 5001 --reload
```

**Tecnologías locales:** El sistema no requiere OPENAI_API_KEY. Stack completamente local:
- STT: openai-whisper (oficial OpenAI, ejecución local)
- Embeddings: SentenceTransformer paraphrase-multilingual-mpnet-base-v2 (768-dim)
- LLM: Ollama qwen2.5:7b (7B parámetros)

**4. Acceder:**

- Web (manual): http://localhost:8080/practica5-web-client/
- Web (Docker): http://localhost/ (puerto 80)
- REST: http://localhost:8080/practica5-rest-service/resources/
- Python: http://localhost:5001/

**Credenciales de prueba:** `hongda/12345`, `songhe/23456`

## Pruebas

### Upload y streaming

```bash
# 1. Subir video
curl -X POST http://localhost:8080/.../video/register \
  -H "Authorization: Bearer $TOKEN" \
  -d "title=Demo&description=Test&filename=demo.mp4&filePath=/tmp/demo.mp4"

# Response: {"id":1,"status":"UPLOADING",...}

# 2. Verificar status
curl http://localhost:8080/.../video/status/1 -H "Authorization: Bearer $TOKEN"
# {"id":1,"status":"PROCESSING",...}
# {"id":1,"status":"PARTIAL_READY",...}  # 360p listo
# {"id":1,"status":"READY",...}          # Todo listo

# 3. Reproducir
# http://localhost:8080/practica5-web-client/jsp/player.jsp?id=1
```

### Procesamiento de curso

```bash
# 1. Crear curso
curl -X POST http://localhost:8080/.../course/create \
  -H "Authorization: Bearer $TOKEN" \
  -d "title=AD&language=es&videoId=1"

# 2. Procesar
curl -X POST http://localhost:8080/.../course/5/process \
  -H "Authorization: Bearer $TOKEN" \
  -d "pdfPath=/tmp/slides.pdf"

# 3. Ver notas (después de ~10 min)
curl "http://localhost:8080/.../course/5/notes?lang=es" \
  -H "Authorization: Bearer $TOKEN"
```

### Chat RAG

```bash
curl -X POST http://localhost:8080/.../course/5/chat \
  -H "Authorization: Bearer $TOKEN" \
  -d "question=¿Qué es REST?&language=es"

# Response:
# {
#   "success": true,
#   "answer": "REST es un estilo arquitectónico...",
#   "sources": [{"chunk_id": 12}, {"chunk_id": 15}],
#   "language": "es"
# }
```