FROM nginx:1.27-alpine
# Fill in these variables of the template when the image starts.
ENV BACKEND_URL=http://backend:8000 \
    NGINX_ENTRYPOINT_LOCAL_RESOLVERS=1 \
    NGINX_ENVSUBST_FILTER="^(BACKEND_URL|NGINX_LOCAL_RESOLVERS)$"
COPY templates/ /etc/nginx/templates/
COPY src/ /usr/share/nginx/html/
