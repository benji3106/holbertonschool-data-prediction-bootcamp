# --- Étape 1 : build de production React / Vite ---
FROM node:22-bookworm-slim AS build
WORKDIR /app

# Installation reproductible à partir du package-lock.json
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
# URL de l'API vue par le NAVIGATEUR : chemin relatif servi par Nginx (jamais backend:8000)
ARG VITE_API_URL=/api
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build

# --- Étape 2 : fichiers statiques servis par Nginx (aucun Node.js ni serveur Vite) ---
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
