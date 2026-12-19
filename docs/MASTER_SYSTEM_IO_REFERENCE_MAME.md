# SMS I/OのMAME対照

2026-12-19、tque 3272。読取り比較のみ。指定された`D:\home\source\vhdl\SMS_MiSTer`の調査を優先し、本書は別実装との独立対照とする。**他実装との一致は実機の証明ではない**。今回、MAMEの起動・ROM実行、ソースの移植、当エミュレーターのruntime変更は行っていない。

## 固定参照とライセンス

MAMEの取得時masterを`ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359`に固定した。全体の[COPYING](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/COPYING)はMAME全体をGPLとして案内するが、以下の対象ファイルは先頭にBSD-3-Clauseを明記する。比較用コピーはGit除外の`.work/mastersystem-io-reference/`のみ。文書にはコードを転載せず、比較結果を記す。

| ファイル | Git blob | 主な確認箇所 |
|---|---|---|
| [sms.cpp](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/src/mame/sega/sms.cpp) | `b494978702c4368f2f18798d883ec21b12bda74b` | I/O map 299〜364、機種構成923〜960 |
| [sms_m.cpp](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/src/mame/sega/sms_m.cpp) | `a6aa4f902051a21f1f7316b6d2df71b7326e4ca9` | pad245〜352、FM355〜422、Mark III735〜810、起動856〜1033 |
| [sms.h](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/src/mame/sega/sms.h) | `2b68a72498ce1721dae874736cd34ba0b340e7a9` | IO_CHIP=$04等の定義 |
| [fm_unit.cpp](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/src/devices/bus/sg1000_exp/fm_unit.cpp) | `339b41254b26ec27349579d730dbbe63b60cd3e2` | FM-70のdecode105〜150、音源切替153〜174 |

## 採用されている挙動と相違

| 項目 | 固定MAMEの実装 | 当プロジェクトでの扱い |
|---|---|---|
| 日本SMS $3E bit2 | 共通pad関数を使い、**セットで無効**。日本版例外はなく、無効時は$FF | 一次報告の「クリアで無効」との矛盾を解決する対照にはなるが、単独で確定しない。保護を自動解除しない |
| 日本SMS decode | $3E/$3F書込はexact。pad読出しは$C0/$C1・$DC/$DDのみ。海外の$3E/$3F・padは通常の偶奇ミラー | 今回確認済みの内部I/O区別と整合 |
| TH/TR | 日本TH output読戻しは0、海外は出力値。inputは端子状態に加えて短いTH入力ラッチを処理。TR outputは接続ポートへ値を出し、pad読出しに反映 | 通常パッドの単純な値と、実周辺機器の線・ラッチ動作を区別する。MAMEの線処理を今回移植しない |
| Mark III $3E/$3F | `sg1000m3_io`では両ポートが存在しないと明記し、mapしない。メディア優先もソフト$3Eでなくカートリッジ有無の経路 | I/O一覧のMark III欄に3E/3Fがあることと相違。資料・指定HDLとの照合対象 |
| Mark III $DD | 通常padは共通input採取の値をそのまま返す。TH状態は起動時1、Mark IIIのTH callbackを無効化し、別にpin7をgroundへ出力設定する | この実装の通常経路ではDD7/6はhighを保持する。**端子GNDから読出し0は導いていない**。実機の未使用ビット値を確定する根拠とはしない |
| 未接続バス | mapの未接続値、pad無効時とも$FFを使う | 2026年のカートリッジ依存の実測や当側の保持近似とは一致しない。MAMEの$FFを実機定数として採用しない |

## FM decodeとカウンター

日本SMS内蔵FMは$F0/$F1書込、$F2読書込をexactでmapする。$F0のアドレスを6bitに制限する。これらのハンドラーはpad側の$3E bit2チェックを通らず、$F2はpad無効中も読める。$F2低2bitは音源切替、bits7/6/5は12bit C-Syncカウンターのbits11/7/3、bits4..2は0。カウンターはresetで0、C-Sync callbackごとに加算し$FFFで折り返す。callbackと物理C-Sync波形の厳密な対応までは本比較の対象外。

Mark IIIのFM-70は別の拡張経路である。$C0..$C7のmapにmirror $38があり、拡張offset0..3はFMユニットが占有する。offset0=アドレス、1=データ、2/3=制御で、**読出しは0..3全部が制御bit0**。そのため$C0/$C1もFMに取られ、$DC/$DD（offset4/5）はpadに残る。$F0/$F1/$F2/$F3も同じミラーに入る。制御はbit0のみで、bit1は保持しない。

FM-70でFM有効時にPSGを消す挙動は実装されているが、ファイルのTODOに**仮定であり確認が必要**と明記されている。内蔵FMの2bit制御と同一視しない。音源本体のDSPは今回読んでいない。

## 起動の方針

日本SMSのFM制御とC-Sync counterはresetで0、I/O制御は$FF。BIOSなしのSMS系では$3Eを$A8相当にする経路がある。ただしMAMEはBIOSの有無・容量を選別して実行し、当側のBIOSなし合成起動とは異なる。日本カートリッジスロットを持つ機種のRAMを$F0で埋める箇所も、特定ソフトの互換性対策だとコメントされている。これらを全実機の初期値として流用しない。

## 結論と残件

この対照から、JP bit2のセット無効、Mark IIIの3E/3F非実装、Mark III padとFM拡張のdecodeを、指定SMS_MiSTerおよび既存一次資料と比較できる。MAME側にも明示的な仮定・互換性対策・未接続固定値があるため、採用可否はメインで判断し、他実装一致だけで段階4の未確認事項を解消済みにしない。
