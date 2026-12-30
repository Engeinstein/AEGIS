module.exports = {
  apps: [
    {
      name: "aegis-terminal",
      script: "python",
      args: "-m uvicorn aegis.api.app:app --host 0.0.0.0 --port 8000",
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: "1G",
      env: {
        NODE_ENV: "production",
        AEGIS_ENV: "production",
        LOG_LEVEL: "INFO"
      },
      error_file: "./logs/err.log",
      out_file: "./logs/out.log",
      log_date_format: "YYYY-MM-DD HH:mm:ss"
    }
  ]
};
