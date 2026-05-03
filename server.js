const http = require('http');
const fs = require('fs');
const path = require('path');

const port = Number(process.env.PORT || 4000);
const root = __dirname;

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.csv': 'text/csv; charset=utf-8',
  '.json': 'application/json; charset=utf-8'
};

function send(res, status, body, type = 'text/plain; charset=utf-8') {
  res.writeHead(status, { 'Content-Type': type });
  res.end(body);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://localhost:${port}`);
  const requestedPath = url.pathname === '/' ? '/public/index.html' : url.pathname;
  const filePath = path.normalize(path.join(root, requestedPath));

  if (!filePath.startsWith(root)) {
    return send(res, 403, 'Forbidden');
  }

  fs.readFile(filePath, (error, content) => {
    if (error) {
      return send(res, 404, 'Not found');
    }

    const type = mimeTypes[path.extname(filePath)] || 'application/octet-stream';
    return send(res, 200, content, type);
  });
});

server.listen(port, () => {
  console.log(`Nifty 100 dashboard running at http://localhost:${port}`);
});
