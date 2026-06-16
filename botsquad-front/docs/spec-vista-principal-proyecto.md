# Especificación: Vista Principal de Proyecto

## 1. Acceso a la Vista
- Esta vista se accede desde el botón **Iniciar** ubicado en la página inicial de la aplicación.
- Al ingresar, el usuario debe visualizar la estructura general del proyecto seleccionado, con un diseño moderno, agradable y llamativo, priorizando la claridad y la experiencia de usuario.

---

## 2. Estructura General
La pantalla se divide en dos grandes secciones principales:
- **Header horizontal superior** (barra superior)
- **Navbar vertical lateral** (barra lateral izquierda)

---

## 3. Header Horizontal (Barra Superior)
- **Diseño:**
  - Debe ocupar todo el ancho de la pantalla, con un fondo que contraste y resalte sobre el contenido.
  - El diseño debe ser limpio, moderno y visualmente atractivo.
- **Contenido:**
  - **Miga de pan (Breadcrumb):**
    - Ubicada a la izquierda del header.
    - Debe mostrar la ruta de navegación actual, por ejemplo:  `Gestión Hogar / Overview / Summary`
    - Cada segmento debe ser clickeable para navegar hacia atrás en la jerarquía del proyecto.
    - El nombre del proyecto (ejemplo: "Gestión Hogar") debe estar destacado.
  - **Usuario:**
    - En la parte derecha del header, deben mostrarse las iniciales del usuario logueado, dentro de un círculo o avatar.
    - Al hacer clic sobre las iniciales, debe desplegarse un menú con opciones de usuario (por ejemplo: cerrar sesión, perfil, etc.).

---

## 4. Navbar Vertical (Barra Lateral Izquierda)
- **Diseño:**
  - Debe ocupar toda la altura de la pantalla, con un fondo diferenciado del contenido principal.
  - Debe ser colapsable: al contraer, solo se muestran los iconos de cada sección.
  - El diseño debe ser intuitivo, con iconografía clara y colores que ayuden a la navegación.

- **Comportamiento según estado:**
  - **Si el usuario NO tiene proyectos creados:**
    - El navbar debe mostrar únicamente un mensaje o botón destacado: `Crear nuevo proyecto`.
    - Al crear el primer proyecto, se muestra la estructura completa del navbar.
  - **Si el usuario NO tiene features creadas:**
    - En la sección de Features, mostrar un botón destacado: `Crear nueva feature`.
    - Al crear la primera feature, se listan todas las features creadas normalmente.

- **Contenido cuando hay proyectos:**
  - **Proyecto Seleccionado:**
    - En la parte superior, mostrar el nombre y/o icono del proyecto actualmente seleccionado.
    - Al lado, un botón "+" para agregar un nuevo proyecto.
  - **Sección "Overview":**
    - Incluye dos subcomponentes:
      - **Summary:**  Muestra información general del proyecto, como descripción, estadísticas, miembros, etc.
      - **Dashboards:**  Acceso a paneles de control o reportes visuales del proyecto.
    - Ambos deben estar accesibles desde el navbar y resaltarse cuando estén activos.
  - **Sección "Features":**
    - Debe incluir un botón "+" para agregar una nueva feature.
    - Debajo, se listan todas las features creadas, cada una como un ítem navegable.
    - El listado debe ser dinámico y permitir seleccionar una feature para ver su detalle.
  - **Parte Inferior del Navbar:**
    - **Botón "Project Settings":**  Permite acceder a la configuración del proyecto o cambiar de proyecto.
    - **Botón para contraer/expandir el navbar:**  Al contraer, solo se muestran los iconos de cada sección. Al expandir, se muestra el nombre y los detalles de cada sección.

---

## 5. Consideraciones de Diseño
- El diseño debe ser **agradable, moderno y llamativo**, utilizando una paleta de colores consistente con la identidad visual de la aplicación.
- Deben usarse sombras, bordes suaves y animaciones sutiles para mejorar la experiencia de usuario.
- La interfaz debe ser **responsiva**, adaptándose correctamente a diferentes tamaños de pantalla.
- Los iconos deben ser claros y representativos de cada sección.
- El contraste y la legibilidad deben estar garantizados en todos los elementos.

---

## 6. Comportamiento General
- Al seleccionar una sección o feature en el navbar, el contenido principal debe actualizarse dinámicamente sin recargar la página.
- El estado activo de cada sección debe estar claramente indicado.
- El usuario debe poder navegar fácilmente entre proyectos, secciones y features.
- El acceso a la configuración y la opción de contraer el navbar deben estar siempre visibles en la parte inferior.

---

Este documento sirve como base para la especificación formal de la vista principal del proyecto. Si se requiere adaptar el formato, se puede modificar según las necesidades del equipo.
