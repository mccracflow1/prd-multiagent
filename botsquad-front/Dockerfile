# ── Runtime nginx (dist pre-buildeado en el host) ─────────────────────────────
FROM nginx:1.27-alpine

# Copiar el bundle estático ya compilado desde el host
COPY dist/botsquad-front/browser /usr/share/nginx/html

# Configuración nginx: SPA fallback (todas las rutas → index.html)
RUN printf 'server {\n\
    listen 4200;\n\
    root /usr/share/nginx/html;\n\
    index index.html;\n\
    location / {\n\
        try_files $uri $uri/ /index.html;\n\
    }\n\
}\n' > /etc/nginx/conf.d/default.conf

EXPOSE 4200

CMD ["nginx", "-g", "daemon off;"]
