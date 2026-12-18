FROM nginx:1.27-alpine

RUN rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/nginx.conf
COPY index.html style.css script.js /usr/share/nginx/html/

RUN chmod 644 /etc/nginx/nginx.conf \
    && chmod 755 /usr/share/nginx/html \
    && chmod 644 /usr/share/nginx/html/* \
    && chown -R nginx:nginx /etc/nginx/nginx.conf /var/cache/nginx /var/log/nginx /etc/nginx/conf.d /usr/share/nginx/html

USER nginx

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
