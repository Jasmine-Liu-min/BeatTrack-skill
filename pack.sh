#!/bin/bash
# 打包 BeatTrack 2.1 工具包（不含历史数据和示例）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT="$SCRIPT_DIR/BeatTrack2.1.tar.gz"

cd /tmp && rm -rf _bt_pack
mkdir -p _bt_pack/BeatTrack2.1/{input,output,history}

cd "$SCRIPT_DIR"
cp -r .kiro _bt_pack/BeatTrack2.1/
cp requirements.txt README.md _bt_pack/BeatTrack2.1/
touch _bt_pack/BeatTrack2.1/input/.gitkeep _bt_pack/BeatTrack2.1/output/.gitkeep

cat > _bt_pack/BeatTrack2.1/history/README.txt << 'EOF'
请将以下文件放入此目录：
1. 埋点整合表.xlsx（从飞书导出）
2. 每个历史需求建一个子文件夹，放入需求文档 + 埋点设计 DOCX
EOF

cd /tmp/_bt_pack && tar czf "$OUT" BeatTrack2.1/
rm -rf /tmp/_bt_pack
echo "已打包: $OUT ($(du -h "$OUT" | cut -f1))"
