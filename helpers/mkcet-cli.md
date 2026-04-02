# 1. Generate the files (creates smart-algo.test.pem and smart-algo.test-key.pem)
mkcert smart-algo.test

# 2. Create the directory if it doesn't exist
mkdir -p certs

# 3. Move and rename the files
mv smart-algo.test.pem certs/local-cert.pem
mv smart-algo.test-key.pem certs/local-key.pem
