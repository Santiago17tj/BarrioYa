# BarrioYa — La Superapp del Barrio

> **Conectando tu comunidad con servicios hiperlocales en menos de 2 km y 25 minutos**

[![Estado](https://img.shields.io/badge/estado-en%20desarrollo-yellow)](https://github.com/Santiago17tj/BarrioYa)
[![Tecnología](https://img.shields.io/badge/tech-HTML%20%7C%20CSS%20%7C%20JavaScript-informational)](https://github.com/Santiago17tj/BarrioYa)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Deploy](https://img.shields.io/badge/deploy-Vercel-blue)](https://barrioya-theta.vercel.app)

---

## 📋 Tabla de Contenidos

1. [Descripción del Proyecto](#descripción-del-proyecto)
2. [Análisis Técnico](#análisis-técnico)
3. [Características Principales](#características-principales)
4. [Estructura del Proyecto](#estructura-del-proyecto)
5. [Instrucciones de Instalación y Uso](#instrucciones-de-instalación-y-uso)
6. [Componentes y Páginas](#componentes-y-páginas)
7. [Variables de Entorno](#variables-de-entorno)
8. [Deployment](#deployment)
9. [Contribución](#contribución)
10. [Licencia](#licencia)

---

## 📱 Descripción del Proyecto

### ¿Qué es BarrioYa?

**BarrioYa** es una plataforma web moderna diseñada como superapp que conecta residentes y negocios dentro de un radio de cobertura hiperlocal (máximo 2 km) en Bucaramanga, Colombia. 

### Propuesta de Valor

BarrioYa resuelve la necesidad de acceso rápido y confiable a servicios locales mediante:

- **Domicilios desde tu barrio** — Entrega desde panaderías, tiendas y restaurantes cercanos (desde $2.000 COP)
- **Paseo de mascotas** — Paseadores verificados del barrio (desde $8.000 COP)
- **Mandados** — Pagos de servicios, diligencias y vueltas locales (desde $3.000 COP)
- **Técnicos & Tutores** — Plomeros, electricistas, refuerzo escolar sin intermediarios (desde $15.000 COP)

### Mercado Target

| Segmento | Descripción |
|----------|-----------|
| **Consumidores** | Residentes de estratos 2–4 en Bucaramanga, profesionales, home office, adultos mayores |
| **Negocios** | Panaderías, tiendas, restaurantes, paseadores, mandaderos y técnicos del barrio |
| **Cobertura Piloto** | Comunas 5, 14 y 15 de Bucaramanga |
| **Expansión Futura** | Cúcuta, Floridablanca, Barrancabermeja (2026) |

### Ventajas Competitivas

✅ **Sin comisiones abusivas** — Suscripción mensual asequible para comercios  
✅ **Cercanía** — Todo a menos de 2 km  
✅ **Velocidad** — Entrega en menos de 25 minutos  
✅ **Confianza** — Negocios y personas que ya existen en tu barrio  
✅ **Omnicanal** — Acceso por web, app móvil y WhatsApp  
✅ **24/7** — Disponibilidad permanente  

---

## 🏗️ Análisis Técnico

### Stack Tecnológico

```
Frontend:
├── HTML5                      (Estructura semántica y PWA)
├── CSS3                       (Diseño responsive, animaciones, variables CSS)
├── JavaScript Vanilla         (Lógica SPA, rutas, gestión de estado)
└── Bibliotecas Externas
    ├── GSAP 3.12.2           (Animaciones avanzadas, ScrollTrigger)
    ├── Atropos 2.0.2         (Efecto parallax 3D)
    ├── Leaflet 1.9.4         (Mapas interactivos para tracking)
    ├── Chart.js 4.4.1        (Gráficos para dashboard admin)
    ├── Phosphor Icons         (Librería de iconos)
    └── Outfit Font            (Tipografía principal)

DevOps, Backend & Build:
├── FastAPI + Python 3         (API REST en /api/main.py)
├── Supabase PostgreSQL        (Persistencia de catálogo, pedidos y auth)
├── Service Worker (sw.js)     (PWA, cache offline v23)
├── Manifest.json              (Instalación en escritorio/móvil)
└── Vercel                     (Hosting estático + Serverless Functions)
```

### Composición del Código

| Lenguaje | Porcentaje | Descripción |
|----------|-----------|------------|
| **HTML** | 33.8% | Estructura de páginas y componentes |
| **CSS** | 25.7% | Estilos, layout responsive, animaciones |
| **JavaScript** | 20.8% | Lógica de negocio, interactividad, rutas SPA |
| **Python** | 19.7% | Scripts de configuración y utilidades (backend) |

### Arquitectura del Código

#### Modelo SPA (Single Page Application)

BarrioYa implementa un **router de hash** nativo para navegar entre vistas sin recargar la página:

```javascript
// Rutas principales definidas en js/router.js
hash → #checkout     (Carrito y pago)
hash → #tracking     (Seguimiento de pedido)
hash → #bot-demo     (Chat bot de IA)
hash → #profile      (Perfil de usuario)
hash → #             (Home/Landing)
```

#### Sistema de Animaciones (GSAP + ScrollTrigger)

```javascript
// js/gsap-animations.js
- Preloader sincronizado (2.5s splash screen)
- Hero entrance: stagger de elementos
- Scroll triggers: fade-in en secciones
- Parallax 3D: Atropos en login comercios
- Transiciones suaves: ease.out, expo.out
```

#### Gestión del Estado

- **LocalStorage** — Carrito, preferencias de usuario, tokens de sesión
- **SessionStorage** — Datos temporales de tracking
- **Service Worker** — Cache estratégico (network-first)

#### Progressive Web App (PWA)

```json
manifest.json
{
  "name": "BarrioYa — La Superapp del Barrio",
  "display": "standalone",
  "start_url": "/index.html",
  "icons": [192x192, 512x512, maskable],
  "theme_color": "#00C853",
  "categories": ["lifestyle", "shopping", "food"]
}
```

**Ventajas PWA:**
- Instalable en escritorio y móvil
- Funciona offline con cache inteligente
- Actualización automática con Service Worker v23
- Reducción de datos en conexiones lentas

#### Service Worker (sw.js)

```javascript
// Estrategia: Network First
1. Intenta traer recursos de la red
2. Si está offline, busca en cache
3. Si no está en cache, muestra offline.html o SVG placeholder
4. Cache automático de versión (barrioYa-v23)
5. Limpieza agresiva de caches antiguos
```

### Optimizaciones de Performance

✅ **Lazy loading** — Imágenes y videos cargan bajo demanda  
✅ **Minificación** — CSS/JS versionado (v=34)  
✅ **WebP** — Formato moderno de imágenes  
✅ **Cache headers** — Vercel configura expiraciones automáticas  
✅ **Código dividido** — Múltiples CSS por sección (styles.css, cart.css, tracking.css)  
✅ **Zero JQuery** — Solo Vanilla JS + GSAP  

---

## ⭐ Características Principales

### 1. **Landing Page Dinámica**
- Hero con preloader animado (2.5s splash screen)
- Secciones interactivas con scroll reveal
- Testimonios de usuarios (avatares: María, Josué, 3 Minutos)
- Mapa estilizado de cobertura
- Glassmorphism navbar con logo BarrioYa
- CTA flotante de WhatsApp

### 2. **Sistema de Servicios**
- **Domicilios** — Carrito interactivo, selección de negocios
- **Mascotas** — Búsqueda de paseadores por zona
- **Mandados** — Formulario de solicitud rápida
- **Técnicos & Tutores** — Perfiles de profesionales verificados

### 3. **Bot de WhatsApp IA**
- Chat conversacional simulado (`bot-demo.html`)
- Procesamiento de pedidos natural language
- Sugerencias inteligentes basadas en preferencias
- Historial de conversación
- Estados de typing indicator

### 4. **Dashboard Admin para Comercios**
- Panel de control en tiempo real (`admin/index.html`)
- KPIs: Ingresos, pedidos, ticket promedio, activos
- Gráficos con Chart.js (ingresos diarios, horas pico, estado pedidos)
- Tablero Kanban de pedidos (Nuevos → Preparando → Enviados → Entregados)
- Gestión de menú (agregar/editar productos)
- Seguimiento de domiciliarios
- Analítica avanzada

### 5. **Sistema de Rastreo (Tracking)**
- Mapa interactivo con Leaflet
- Ubicación del repartidor en tiempo real
- ETA estimado de entrega
- Estado del pedido actualizado
- Notificaciones push

### 6. **Autenticación & Perfil**
- Login para comercios (`login-comercios.html`)
- Efecto parallax 3D con Atropos.js
- Perfil de usuario (`#profile`)
- Logout seguro con limpieza de sesión
- Validación de tokens

### 7. **Formulario de Afiliación**
- Captura de datos de negocios (`afiliados.html`)
- Campos: nombre, tipo, teléfono, barrio, WhatsApp Business
- Integración con WhatsApp para follow-up automático
- Confirmación visual y redirección

### 8. **PWA e Instalabilidad**
- Instalable como app en celulares y escritorio
- Función offline con página `offline.html`
- Sincronización de datos en background
- Notificaciones web

---

## 📁 Estructura del Proyecto

```
BarrioYa/
├── 📄 index.html                    # Landing page principal (SPA)
├── 📄 servicios.html                # Detalle de servicios + menú interactivo
├── 📄 afiliados.html                # Formulario de afiliación de negocios
├── 📄 login-comercios.html          # Login con efecto Atropos 3D
├── 📄 bot-demo.html                 # Chat bot IA de WhatsApp
├── 📄 checkout.html                 # Carrito de compras (integrado en SPA)
├── 📄 tracking.html                 # Rastreo de pedido con mapa Leaflet
├── 📄 offline.html                  # Página offline para PWA
├── 📄 manifest.json                 # Configuración PWA
├── 📄 sw.js                         # Service Worker (v11, cache strategy)
├── 📄 vercel.json                   # Configuración de deploy Vercel
├── 📄 serve.json                    # Configuración para serve local
│
├── 📁 css/
│   ├── styles.css                   # Estilos globales y variables CSS
│   ├── cart.css                     # Estilos del carrito
│   ├── tracking.css                 # Estilos del tracking
│   ├── profile.css                  # Estilos del perfil
│   ├── bot-demo.css                 # Estilos del chat bot
│   ├── bot-demo-light.css           # Tema claro del bot
│   └── landing-revamp.css           # Estilos modernos de landing (arquetipo Bento)
│
├── 📁 js/
│   ├── main.js                      # Lógica principal, router hash
│   ├── config.js                    # Configuración global (URLs, constantes)
│   ├── auth.js                      # Sistema de autenticación y sesión
│   ├── cart.js                      # Gestión de carrito y pedidos
│   ├── menu-page.js                 # Lógica de menú y productos
│   ├── checkout.js                  # Lógica de checkout y pago
│   ├── tracking.js                  # Lógica de rastreo con Leaflet
│   ├── bot-demo.js                  # Lógica del chat bot IA
│   ├── router.js                    # Sistema de rutas SPA
│   └── gsap-animations.js           # Animaciones con GSAP + ScrollTrigger
│
├── 📁 admin/
│   ├── index.html                   # Dashboard admin (KPIs, gráficos, tablero)
│   ├── admin.js                     # Lógica del dashboard
│   └── admin.css                    # Estilos del dashboard
│
├── 📁 assets/
│   ├── BarrioYalogo.png             # Logo principal
│   ├── logo-barrioya-horizontal.svg # Logo horizontal (SVG)
│   ├── icon-192.png                 # Icono PWA 192x192
│   ├── icon-512.png                 # Icono PWA 512x512
│   ├── icon-maskable-192.png        # Icono maskable PWA
│   ├── icon-maskable-512.png        # Icono maskable PWA
│   ├── apple-touch-icon.png         # Icono para iOS
│   ├── hero-mockup.png              # Mockup hero
│   ├── video-domicilios.mp4         # Video servicios domicilios
│   ├── video-mascotas.mp4           # Video servicios mascotas
│   ├── video-mandados.mp4           # Video servicios mandados
│   └── video-tecnicos.mp4           # Video servicios técnicos
│
├── 📁 docs/
│   └── (Documentación técnica y especificaciones)
│
├── 📁 supabase/
│   └── (Configuración de base de datos Supabase, en roadmap)
│
├── 📄 BarrioYa_Requerimientos_Frontend.md  # Especificación de requerimientos
├── 📄 design_guidelines.json               # Guía de diseño (colores, tipografía)
├── 📄 database_setup.sql                   # Setup de base de datos SQL
├── 📄 database_setup_es.sql                # Setup en español
├── 📄 .gitignore                           # Archivos ignorados
├── 📄 .vercelignore                        # Archivos ignorados por Vercel
├── 📄 .gitconfig                           # Configuración git local
└── 📄 check-vercel.js                      # Script de verificación Vercel
```

### Archivos Clave Explicados

| Archivo | Propósito |
|---------|-----------|
| **index.html** | Entrada principal, landing page + SPA con router hash |
| **sw.js** | Service Worker para PWA, cache strategy network-first |
| **manifest.json** | Configuración de aplicación instalable |
| **js/main.js** | Orquestación de rutas, inicialización global |
| **js/auth.js** | Sistema de tokens, login/logout, sesión |
| **css/landing-revamp.css** | Diseño moderno tipo Bento, animaciones scroll |
| **admin/index.html** | Dashboard exclusivo para comercios afiliados |
| **gsap-animations.js** | Timeline de animaciones con GSAP + ScrollTrigger |

---

## 🎨 Identidad Visual y Diseño

### Paleta de Colores

```css
/* Variables CSS (en styles.css) */

--color-primary-green:    #00C853    (Verde vibrante - CTAs principales)
--color-primary-hover:    #00E05D    (Verde más claro - hover)
--color-accent-yellow:    #FFB400    (Amarillo cálido - acentos)
--color-accent-orange:    #FF5A3C    (Naranja energético - énfasis)

--color-bg-default:       #FAFAFA    (Fondo claro)
--color-bg-paper:         #FFFFFF    (Tarjetas)
--color-bg-warm:          #FFFBF0    (Fondo cálido)

--color-text-default:     #1F2937    (Texto oscuro)
--color-text-muted:       #4B5563    (Texto secundario)
--color-text-inverted:    #FFFFFF    (Texto sobre oscuro)

--color-shadow-primary:   rgba(0, 200, 83, 0.3)
--color-shadow-secondary: rgba(255, 180, 0, 0.3)
```

### Tipografía

- **Font Family:** Outfit (sans-serif, 9 pesos)
- **Pesos disponibles:** 300, 400, 500, 600, 700, 800, 900
- **Implementación:** Google Fonts CDN

### Archetype de Diseño

- **Tema:** Light (fondo claro)
- **Archetype 1:** Organic/Earthy (colores naturales, formas redondeadas)
- **Archetype 3:** Pastel/Vibrant Pop (colores vibrantes pero amigables)
- **Estilo:** Moderno, barrial, humano — **NO** corporativo ni frío

### Componentes de Diseño

```
Navbar          → Sticky, glassmorphism (blur 16px)
Botones         → Rounded 12-24px, sombras coloridas
Tarjetas        → Rounded 16-24px, soft shadow
Animaciones     → Fade-in, slide-up, scale 1.05
Espaciado       → 8px grid system (1rem = 16px)
Iconos          → Phosphor Icons (regular, fill, duotone, bold)
```

---

## 🚀 Instrucciones de Instalación y Uso

### Requisitos Previos

- **Node.js** 14+ (opcional, solo para development server)
- **npm** o **yarn** (opcional)
- Navegador moderno con soporte PWA (Chrome, Edge, Firefox, Safari iOS 11.3+)
- Conexión a internet para CDNs (GSAP, Leaflet, Chart.js)

### Instalación Local

#### Opción 1: Clonar el Repositorio

```bash
# Clonar el repositorio
git clone https://github.com/Santiago17tj/BarrioYa.git
cd BarrioYa

# Opcional: usar npm para dependencias de desarrollo
npm install

# O usando yarn
yarn install
```

#### Opción 2: Descargar ZIP

```bash
# Descargar y extraer desde GitHub
# Ir a: https://github.com/Santiago17tj/BarrioYa
# Code → Download ZIP
```

### Ejecutar Localmente

#### Opción 1: Servidor Python (Simple)

```bash
# Python 3
python -m http.server 8000

# Python 2
python -m SimpleHTTPServer 8000

# Luego abrir en navegador: http://localhost:8000
```

#### Opción 2: Live Server (Node)

```bash
# Instalar globalmente (opcional)
npm install -g serve

# Ejecutar en el directorio del proyecto
serve .

# O específicamente en puerto 3000
serve . -p 3000
```

#### Opción 3: Vercel CLI (Recomendado)

```bash
# Instalar Vercel CLI
npm install -g vercel

# Ejecutar desarrollo local
vercel dev

# Vercel abre automáticamente en http://localhost:3000
```

#### Opción 4: VS Code Live Server (Extension)

1. Instalar extensión "Live Server" de Ritwick Dey
2. Click derecho en `index.html` → "Open with Live Server"
3. Navegador se abre automáticamente en `http://127.0.0.1:5500`

### Acceder a Diferentes Vistas

Una vez el servidor esté ejecutando, accede a:

```
🏠 Home/Landing:        http://localhost:3000/
📋 Servicios:           http://localhost:3000/servicios.html
🤖 Chat Bot:            http://localhost:3000/bot-demo.html
🏪 Afiliación:          http://localhost:3000/afiliados.html
🔐 Login Comercios:     http://localhost:3000/login-comercios.html
📊 Admin Dashboard:     http://localhost:3000/admin/
🛒 Carrito (Hash):      http://localhost:3000/#checkout
📍 Tracking (Hash):     http://localhost:3000/#tracking
👤 Perfil (Hash):       http://localhost:3000/#profile
```

### Configuración de Desarrollo

#### Ejecutar Backend y Tests

```bash
# Backend FastAPI local (puerto 8000)
pip install -r api/requirements.txt
python api/main.py

# Suite de tests unitarios offline (TestClient)
python -m pytest api/tests/test_api_unit.py -v
```

#### Variables Globales (en `js/config.js`)

```javascript
// En localhost apunta a http://localhost:8000 (o :8001 en puerto 3000)
// En producción usa rutas relativas ('') servidas por Vercel rewrites
const BARYO_PHONE = '573046279171';
const DELIVERY_FEE = 2500;
const MAX_QTY_PER_ITEM = 20;
```

#### Versiones de Assets

Todos los assets están versionados para invalidar cache:

```html
<link rel="stylesheet" href="css/styles.css?v=34">
<script src="js/main.js?v=34"></script>
```

Para actualizar versión global, cambiar en todos los archivos HTML o usar script:

```bash
# (Opcional) Script para actualizar versiones
grep -r "v=34" . --include="*.html" | sed 's/v=34/v=35/g'
```

---

## 📖 Componentes y Páginas

### 1. **index.html** — Landing Page Principal

**Secciones:**
- Preloader animado (splash screen 2.5s)
- Hero con mockup de celular
- Servicios (4 tarjetas)
- ¿Cómo funciona? (pasos)
- Bot WhatsApp CTA
- Para negocios (beneficios)
- Cobertura (mapa estilizado)
- Testimonios (avatares)
- Footer con links

**Características Técnicas:**
- SPA con router hash
- Animaciones GSAP + ScrollTrigger
- PWA instalable
- Responsive mobile-first
- Lighthouse score 90+

---

### 2. **servicios.html** — Detalle de Servicios

**Contenido:**
- Detalle de 4 servicios (domicilios, mascotas, mandados, técnicos)
- Videos autoplay por servicio
- Precios y CTAs
- Menú interactivo con productos
- Grid de productos filtrable
- Carrito integrado

**Scripts:**
- `js/menu-page.js` — Lógica de menú
- `js/cart.js` — Gestión de carrito

---

### 3. **login-comercios.html** — Login Comercios

**Características:**
- Split layout (formulario | 3D Atropos)
- Glassmorphism form
- Efecto parallax 3D en fondo
- Validación básica HTML5
- Redirect a dashboard admin

**Librerías:**
- Atropos 2.0.2 (efecto 3D)
- GSAP (transiciones)

---

### 4. **bot-demo.html** — Chat Bot WhatsApp IA

**Características:**
- Chat conversacional simulado
- Sidebar con opciones rápidas
- Typing indicator
- Procesamiento de lenguaje natural (mock)
- Historial de mensajes
- Sugerencias inteligentes
- Integración WhatsApp (link real)

**Scripts:**
- `js/bot-demo.js` — Lógica del chat

---

### 5. **afiliados.html** — Afiliación Negocios

**Formulario campos:**
- Nombre del negocio
- Tipo de negocio (dropdown)
- Nombre contacto
- Teléfono/WhatsApp
- Barrio/Comuna
- ¿Tiene WhatsApp Business?
- Mensaje opcional

**Comportamiento:**
- Validación cliente-side
- Modal de confirmación
- Redirect a WhatsApp con mensaje predeterminado

---

### 6. **admin/index.html** — Dashboard Admin

**Secciones:**
1. **Dashboard KPIs**
   - Ingresos totales
   - Pedidos totales
   - Ticket promedio
   - Pedidos activos

2. **Gráficos**
   - Ingresos últimos 7 días (Chart.js)
   - Pedidos por hora (últimas 24h)
   - Estado de pedidos (donut)
   - Top 3 productos (podium)

3. **Tablero Kanban**
   - Nuevos pedidos
   - En preparación
   - Enviados
   - Entregados

4. **Gestión de Menú**
   - Agregar productos
   - Editar precios
   - Activar/desactivar

5. **Domiciliarios**
   - Lista de repartidores
   - Estado (en línea/offline)
   - Pedidos activos

6. **Analítica**
   - Satisfacción del cliente
   - Horas pico
   - Ingresos vs gastos

**Autenticación:**
- Verificación de sesión en `js/auth.js`
- Redirect a login si no hay token
- Logout con limpieza de estado

---

### 7. **Vistas Embebidas (Hash Routes)**

Aunque no son archivos separados, son rutas integradas en `index.html`:

#### `#checkout` — Carrito y Pago

```javascript
// Carrito virtual
- Agregar productos
- Aumentar/disminuir cantidad
- Quitar items
- Resumen de orden
- Métodos de pago (Nequi, Daviplata, Bancolombia, efectivo)
- Confirmación de pedido
```

#### `#tracking` — Rastreo de Pedido

```javascript
// Mapa interactivo
- Ubicación del repartidor (Leaflet)
- Ubicación del cliente
- Ruta hacia el destino
- ETA actualizado
- Estado del pedido
- Chat con repartidor
```

#### `#profile` — Perfil de Usuario

```javascript
// Información del usuario
- Avatar
- Nombre
- Email
- Teléfono
- Direcciones guardadas
- Historial de pedidos
- Favoritos
- Opciones de privacidad
```

---

## 🔧 Variables de Entorno

Crear archivo `.env` (no incluido en git):

```env
# API Backend
VITE_API_URL=https://api.barrioya.dev

# Supabase (en roadmap)
VITE_SUPABASE_URL=https://xxxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJxxxxx

# WhatsApp
VITE_WHATSAPP_NUMBER=+573046279171
VITE_WHATSAPP_API_KEY=xxx

# Mapas (Leaflet / Google Maps)
VITE_LEAFLET_TILE_PROVIDER=https://tiles.openstreetmap.org/{z}/{x}/{y}.png

# Firebase (opcional)
VITE_FIREBASE_API_KEY=xxx
VITE_FIREBASE_PROJECT_ID=barrioya-dev

# Modo
VITE_ENV=development
VITE_DEBUG=true
```

**Nota:** El backend FastAPI vive en `api/main.py` y se despliega en Vercel junto al frontend estático mediante rewrites en `vercel.json`.

---

## 🌐 Deployment

### Deployment en Vercel (Recomendado)

BarrioYa está **automáticamente desplegado en Vercel** en cada push a `main`:

**URL de Producción:** https://barrioya-theta.vercel.app

#### Configuración Vercel

```json
// vercel.json
{
  "version": 2,
  "rewrites": [
    { "source": "/api/(.*)", "destination": "/api/main.py" },
    { "source": "/docs", "destination": "/api/main.py" },
    { "source": "/redoc", "destination": "/api/main.py" },
    { "source": "/openapi.json", "destination": "/api/main.py" }
  ]
}
```

#### Pasos para Desplegar

1. **Conectar repositorio a Vercel**
   ```bash
   npm install -g vercel
   vercel link
   ```

2. **Configurar variables de entorno en Vercel Dashboard**
   - Ir a Project Settings → Environment Variables
   - Agregar `VITE_API_URL`, `VITE_SUPABASE_URL`, etc.

3. **Deploy automático**
   ```bash
   git push origin main
   # Vercel detecta cambios automáticamente
   ```

4. **Deploy manual (si es necesario)**
   ```bash
   vercel --prod
   ```

### Deployment en GitHub Pages

```bash
# Crear rama gh-pages
git branch gh-pages

# Hacer push
git push origin gh-pages

# GitHub Pages disponible en: https://santiago17tj.github.io/BarrioYa
```

### Deployment en Netlify

```bash
# Instalar Netlify CLI
npm install -g netlify-cli

# Conectar repositorio
netlify init

# Deploy
netlify deploy --prod
```

### Checklist Pre-Deploy

- [ ] Service Worker registrado (`sw.js`)
- [ ] Manifest.json válido (`manifest.json`)
- [ ] Meta tags OpenGraph correctos
- [ ] Favicon presente (`icon-192.png`, `icon-512.png`)
- [ ] Números WhatsApp actualizados
- [ ] URLs de API correctas
- [ ] HTTPS habilitado
- [ ] Headers de seguridad configurados
- [ ] robots.txt y sitemap.xml presentes
- [ ] Lighthouse score ≥ 90

---

## 🤝 Contribución

### Flujo de Trabajo

1. **Fork el repositorio**
   ```bash
   # En GitHub, click en "Fork"
   ```

2. **Clonar tu fork**
   ```bash
   git clone https://github.com/[tu-usuario]/BarrioYa.git
   cd BarrioYa
   ```

3. **Crear rama de feature**
   ```bash
   git checkout -b feature/nombre-feature
   ```

4. **Hacer cambios y commits**
   ```bash
   git add .
   git commit -m "feat: descripción clara del cambio"
   ```

5. **Push a tu fork**
   ```bash
   git push origin feature/nombre-feature
   ```

6. **Crear Pull Request**
   - En GitHub, crea PR hacia `main` del repo original
   - Describe cambios, capturas de pantalla, testing

### Convenciones de Código

- **Idioma:** Español en comentarios, inglés en código
- **Naming:** camelCase para JS, kebab-case para CSS
- **Indentación:** 2 espacios
- **Linter:** ESLint (en fase futura)
- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, etc.)

### Reportar Issues

```markdown
## Descripción del problema
[Describe el issue]

## Pasos para reproducir
1. Ir a...
2. Hacer clic en...
3. Observar comportamiento inesperado

## Comportamiento esperado
[Describe qué debería pasar]

## Capturas/Videos
[Adjunta si es posible]

## Entorno
- Navegador: Chrome 120
- SO: Windows 11 / macOS / Linux
- Dispositivo: Desktop / Móvil
```

---

## 📊 Roadmap

### Fase 1 (✅ Actual)
- [x] Landing page estática (SPA)
- [x] Diseño responsive (mobile-first)
- [x] PWA base
- [x] Chat bot demo
- [x] Formulario afiliación
- [x] Dashboard admin mockup

### Fase 2 (📋 Próximo)
- [ ] Backend con Node.js/Express
- [ ] Base de datos Supabase
- [ ] Autenticación real (OAuth, JWT)
- [ ] API de pedidos
- [ ] Integración WhatsApp Official API
- [ ] Payment Gateway (Wompi, PayU)
- [ ] Geolocalización en tiempo real

### Fase 3 (🚀 Futuro)
- [ ] App móvil nativa (React Native)
- [ ] Algoritmo de matching (IA)
- [ ] Sistema de rating/reviews
- [ ] Notificaciones push
- [ ] Ampliación a otras ciudades
- [ ] Admin panel de BarrioYa (super-admin)

---

## 📝 Documentación Adicional

| Documento | Descripción |
|-----------|-----------|
| `BarrioYa_Requerimientos_Frontend.md` | Especificación completa de features |
| `design_guidelines.json` | Guía de colores, tipografía, componentes |
| `database_setup.sql` | Schema de base de datos (SQL) |
| `auth_testing.md` | Guía de testing de autenticación |

---

## 🔐 Seguridad

### Medidas Implementadas

- ✅ **HTTPS obligatorio** en producción (Vercel)
- ✅ **Headers de seguridad** (CSP, X-Frame-Options, etc.)
- ✅ **Service Worker** valida origen (solo requests al mismo dominio)
- ✅ **Validación HTML5** en formularios
- ✅ **Sanitización** de entrada de usuario
- ✅ **LocalStorage** para datos no sensibles solo

### Recomendaciones Futuras

- [ ] Implementar CORS restrictivo
- [ ] JWT con refresh tokens
- [ ] Rate limiting en API
- [ ] Auditoría de acceso admin
- [ ] Encriptación de datos sensibles

---

## 📞 Contacto & Soporte

| Canal | Link |
|-------|------|
| **WhatsApp** | https://wa.me/573046279171 |
| **Instagram** | https://instagram.com/BarrioYa |
| **TikTok** | https://tiktok.com/@BarrioYa |
| **Issues** | https://github.com/Santiago17tj/BarrioYa/issues |
| **Discussions** | https://github.com/Santiago17tj/BarrioYa/discussions |

---

## 📄 Licencia

Este proyecto está bajo licencia **MIT**.

```
MIT License

Copyright (c) 2025 Santiago17tj

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

Ver `LICENSE` para detalles completos.

---

## 🙌 Agradecimientos

**BarrioYa** fue desarrollado con apoyo de:

- 🎓 **Fondo Emprender SENA** — Financiamiento de startup
- 👥 **Comunidad de Bucaramanga** — Feedback y validación
- 💻 **Open Source Community** — Herramientas utilizadas:
  - GSAP (animaciones)
  - Leaflet (mapas)
  - Chart.js (gráficos)
  - Phosphor Icons (iconografía)
  - Google Fonts (tipografía)

---

## 🎯 Próximos Pasos

1. **Para desarrolladores**
   - Fork el repo
   - Revisar [issues open](https://github.com/Santiago17tj/BarrioYa/issues)
   - Enviar PRs con mejoras

2. **Para colaboradores externos**
   - Reportar bugs
   - Sugerir features
   - Ayudar con documentación

3. **Para negocios interesados**
   - Contactar por WhatsApp
   - Llenar formulario de afiliación
   - Participar en programa piloto

---

**Última actualización:** Mayo 2025  
**Versión:** 1.0.0  
**Estado:** En desarrollo activo

---

*Hecho con ❤️ en Bucaramanga, Colombia*  
*"La Superapp del Barrio"*
