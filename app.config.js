// app.json, plus the address the web app is served from (npm run build:web).
module.exports = ({ config }) =>
  process.env.VIZINHO_WEB_BUILD
    ? { ...config, experiments: { ...config.experiments, baseUrl: "/app" } }
    : config;
