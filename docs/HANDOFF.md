# 引継ぎ

- 計画：[PLAN.md](PLAN.md)（利用者が承認、2026-12-11、決めること1〜10はおすすめのとおり）。tque は親 1810、段階1〜6 は 1811〜1816。
- 進め方は ForthSigma と同じ：報告は日本語、段階ごとに codex の読取り専用レビュー、検証した段階は main に commit・push、tque は確かめたらすぐ `tque done`。
- 実行体：ForthSigma の `sigma`（Linux では `/home/fuk/source/zig/ForthSigma/.work/1794/sigma/bin/sigma`、ReleaseFast・`-Dcpu=native`）。このリポジトリの一番上から動かす。
- Z80 は ForthSigma の `90aa028` から写した。直す時は ForthSigma 側と見比べる。
- ゲームの置き場所はまだ聞いていない。ゲームは Git に入れない。

## 今

- 段階1（1811）は済み：`emu/sega/sega.fs`（SG-1000・SC-3000 の本体、8255）と `emu/sega/tms9918.fs`。説明書は `docs/emu/sega`。
  - 試験：`emu/sega/tests/compare_sega.py`（別に書いた `sega_model.py` と、でたらめなプログラムで全ドット・IN・状態を比べる）。種1〜3 の400本×8画面、種7 の48本×40画面で違い0。わざと入れた誤り25個は全部見つかる（誤りを入れる台本は `.work` の外の一時ファイルで、リポジトリにはない）。`test_model.py` でモデルの Z80 が公開データ269,000件と一致。
  - 決めたこと（資料にないもの）：行 L は T 228L+32 の状態を表示、F は T 43776、ポートは I/O サイクルの 2 T 目。データシートの図 2-15 により、マルチカラーの左は上位4ビット（Sean Young の文書と逆）。
  - codex のレビュー2回（`.work/1811/review/`）の指摘7件は直した。
  - 速さの目安：i7 で1画面 約2.5 ms（でたらめなプログラムの1本、窓なし）。
- 次は段階2（1812、マークIII の VDP）。
