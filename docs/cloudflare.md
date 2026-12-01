# Cloudflare Pages 免费托管

gallery.xiaosang.cc 连接本仓库 main，使用 Python 3.12，构建命令为 `python3 -m pip install -r requirements.txt && npm run build:pages`，发布 dist。改网页或在 additions/ 的系列目录中加入图片后推送即可。新图的原图、缩略图、详情图与页面进入同一版本，构建不需要 Cloudflare 密钥。

`gallery-media.xiaosang.cc` 绑定到 `xiaosang-gallery-archive` Pages 项目，直接返回历史 `media/` 和 `originals/`，保持七天缓存与原图下载响应头。日常发布只构建网页仓库。

从包含这两个目录的历史正式构建恢复时，先逐文件校验并生成新的暂存目录，再部署：

```bash
python3 scripts/stage_media_archive.py /path/to/verified-backup /path/to/media-dist
pnpm dlx wrangler@4.169.1 pages deploy /path/to/media-dist --project-name xiaosang-gallery-archive --branch main
```

更新归档前先用预发布分支检查媒体字节、原图下载头和缺失资源的 404。生产部署 `9797554e-1c94-4fde-9dc7-58fe29ec2ed5` 是这次切换验证过的归档版本。若需恢复原有 302，将域名从归档项目解绑，重新绑定到原 `xiaosang-gallery-media` 项目，并将代理 CNAME 指回 `xiaosang-gallery-media.pages.dev`。保留该项目的部署 `9c328940-a188-4bd5-8380-b8a4c21258fe` 供回退。

免费版每个 Pages 站点最多 20,000 个文件，每个文件最多 25 MiB。构建在超出此范围时停止。旧的 /xiaosang-gallery/ 入口由作品集转向新站。
