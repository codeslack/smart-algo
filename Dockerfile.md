# 1. Base stage: Shared for all environments
FROM node:20-alpine AS base
WORKDIR /app
COPY package*.json ./
# Use a cache mount to speed up re-installs
RUN --mount=type=cache,target=/root/.npm npm install
COPY . .

# 2. Development stage: Used for local coding with hot-reload
# To use this: docker build --target dev -t frontend-dev .
FROM base AS dev
ENV NODE_ENV=development
CMD ["npm", "run", "dev"]

# 3. Build stage: Creates the production bundle
FROM base AS build
RUN npm run build

# 4. Production stage: Final slim image serving with Nginx
# To use this (default): docker build -t frontend-prod .
FROM nginx:alpine AS prod
# Copy build artifacts from the 'build' stage
# Adjust 'dist' to 'build' if you are using React/Create React App
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
