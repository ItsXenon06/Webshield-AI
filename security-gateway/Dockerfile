FROM owasp/modsecurity-crs:4.31.0-nginx-202612100312

COPY nginx/conf.d/default.conf.template /etc/nginx/templates/conf.d/default.conf.template

COPY nginx/includes/security-headers.conf /etc/nginx/includes/security-headers.conf

COPY nginx/templates/includes/location_common.conf.template /etc/nginx/templates/includes/location_common.conf.template

USER root
RUN chown nginx:root /etc/nginx/includes && chmod 775 /etc/nginx/includes

USER nginx