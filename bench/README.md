# Reproduce the numbers

The scripts read files and git history only; they never run project code. Python 3.9+, standard library.

```bash
mkdir oss && cd oss
for r in psf/requests pallets/flask expressjs/express axios/axios spf13/cobra gin-gonic/gin \
         BurntSushi/ripgrep spring-projects/spring-petclinic sinatra/sinatra; do
  git clone --depth 450 "https://github.com/$r.git"
done
cd ..

python bench/m1_detect.py oss --names                       # M1: which checks are found
python bench/m2_weaken.py seeded  oss --per-repo 10         # M2: seeded weakenings caught
python bench/m2_weaken.py history oss --commits 400 --flags flags.jsonl   # M2: flags on real history
```

Next.js apps: the same with `nextjs/saas-starter vercel/commerce dubinc/dub documenso/documenso`.

Results drift as these projects get new commits; the commits measured on 2026-11-09 were requests `3c7baaa`, flask `49943b5`, express `43fca52`, axios `a81d62a`, cobra `adbc881`, gin `0f09c3a`, ripgrep `91f5d22`, spring-petclinic `500158f`, sinatra `cb22afd`, saas-starter `6e33e58`, commerce `f7521d5`, dub `6b463b4b`, documenso `fdd0337`. Seeded runs use a fixed random seed (42).
