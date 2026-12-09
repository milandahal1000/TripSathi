FROM node:24.23.0-bookworm-slim

WORKDIR /app

RUN chown node:node /app
USER node

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
