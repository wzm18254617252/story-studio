/**
 * 本地 API 代理（注：此文件不属于 story-studio 原生架构，是额外添加的本地脚本）
 * 作用：在本机 8787 端口起一个转发服务，把 /v1/chat/completions 请求
 *       转发到 NVIDIA NIM 云端接口 integrate.api.nvidia.com。
 * 关键行为：强制把请求里的 stream 改成 false（非流式），
 *           用来规避 TRAE 等客户端对 SSE 流式输出的兼容问题。
 * 用法：node nvidia-proxy.js（需先安装 express 依赖）
 */
const express = require('express');
const https = require('https');
const app = express();

app.use(express.raw({ type: 'application/json' }));

app.post('/v1/chat/completions', (req, res) => {
  let bodyBuf = Buffer.alloc(0);
  req.on('data', chunk => bodyBuf = Buffer.concat([bodyBuf, chunk]));
  req.on('end', () => {
    const payload = JSON.parse(bodyBuf.toString());
    // 强制覆盖为非流式，解决TRAE的SSE兼容问题
    payload.stream = false;

    const postData = JSON.stringify(payload);
    const options = {
      hostname: 'integrate.api.nvidia.com',
      port: 443,
      path: '/v1/chat/completions',
      method: 'POST',
      headers: {
        ...req.headers,
        host: 'integrate.api.nvidia.com',
        'Content-Length': Buffer.byteLength(postData)
      }
    };
    delete options.headers['content-length'];

    const upstream = https.request(options, (upRes) => {
      res.writeHead(upRes.statusCode, upRes.headers);
      upRes.pipe(res);
    });
    upstream.on('error', (err) => {
      console.error('上游错误：', err);
      res.status(500).json({ error: '上游请求失败' });
    });
    upstream.write(postData);
    upstream.end();
  });
});

const PORT = 8787;
app.listen(PORT, () => {
  console.log(`✅ 代理启动成功｜非流式强制版，端口：${PORT}`);
});
