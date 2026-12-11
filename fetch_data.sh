#!/usr/bin/env bash
# Tartarini et al. 2022 데이터셋 중 분석에 실제로 쓰는 파일 하나만 받습니다.
# 전체 저장소 832 MB (.git 402 MB 포함) → 필요한 것은 df_cozie_env.csv 4.5 MB 뿐.
set -e

if [ "$1" = "--quintana" ]; then
  # Quintana et al. 2021 (Zenodo 5502441, CC-BY-4.0) — CSV 2개, 약 300 KB. notebooks/quintana2021_eda.ipynb 용.
  D=data/quintana2021; mkdir -p "$D"
  for f in enth_tabular_merged.csv:40ad180adde47d8d843b511cd5ef457c enth_surveys_renamed.csv:67d54b25d77b342a02b264d002aa907e; do
    name=${f%%:*}; sum=${f##*:}
    curl -fL -o "$D/$name" "https://zenodo.org/api/records/5502441/files/$name/content"
    echo "$sum  $D/$name" | md5sum -c -
  done
  exit 0
fi

if [ "$1" = "--full" ]; then
  # 전체 data/ 14파일 (425 MB + .git 약 400 MB) — scripts/eda_full.py 용. 커밋 57b68c9 고정.
  echo "[전체] data/ 폴더 전체를 커밋 57b68c9 기준으로 받습니다 (약 825 MB)"
  git clone --filter=blob:none --no-checkout https://github.com/FedericoTartarini/dorn-longitudinal-tc-study data/dorn-full
  cd data/dorn-full && git sparse-checkout set data && git checkout -q 57b68c9
  ls -lh data; echo "완료. python scripts/eda_full.py"
  exit 0
fi
REPO=https://github.com/FedericoTartarini/dorn-longitudinal-tc-study
DEST=data/dorn-longitudinal-tc-study/data
mkdir -p "$DEST"

echo "[방법 1] 파일 하나만 직접 내려받기 (git 불필요, 약 4.5 MB)"
if curl -fL -o "$DEST/df_cozie_env.csv" \
   "https://raw.githubusercontent.com/FedericoTartarini/dorn-longitudinal-tc-study/main/data/df_cozie_env.csv"; then
  ls -lh "$DEST/df_cozie_env.csv"
  echo "완료. 저장소 루트에서  ./run_all.sh  실행하세요."
  exit 0
fi

echo "[방법 2] sparse clone 으로 재시도 (약 5 MB 전송)"
rm -rf data/dorn-longitudinal-tc-study
git clone --filter=blob:none --sparse --depth 1 "$REPO" data/dorn-longitudinal-tc-study
cd data/dorn-longitudinal-tc-study
git sparse-checkout set data/df_cozie_env.csv
ls -lh data/df_cozie_env.csv
echo "완료."
