# Frontend: Nginx serves the static page and proxies /api/ to the backend.
FROM nginx:alpine

# Replace the image's default site config with ours.
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Static files (no build step - plain HTML and JS).
COPY html/ /usr/share/nginx/html/

# The base image already exposes port 80 and starts nginx in the foreground.
