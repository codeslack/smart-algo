# filename: D:\16102026\SmartAlgo\frontend\Dockerfile

# Base stage for dev and build
FROM node:20-alpine AS base
WORKDIR /app
COPY package*.json ./
RUN npm install
# RUN cli
COPY . .

# Development stage (npm run dev)
FROM base AS dev
CMD ["npm", "run", "dev"]

# Production build stage
FROM base AS build
RUN npm run build

# Production runtime (nginx serving dist)
FROM nginx:alpine AS prod
COPY --from=build /app/dist /usr/share/nginx/html

