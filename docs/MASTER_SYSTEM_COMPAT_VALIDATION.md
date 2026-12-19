# 日本版・Mark III互換構成の独立検証

2026-12-19、tque 3279。対象は[承認済みの互換方針](MASTER_SYSTEM_COMPAT_DESIGN.md)による新モデル12～15。独立したI/O期待値と、提供済みのデモROMを元ZIPから直接実行して検証した。実機の試験・実音の試聴は行っていない。

## 条件と対象

実行はPowerShellからPATH上の`Sigma 0.15.5`。実行体のSHA-256は`cea07fdd634718dd5123e11d9dd42cfecb57646b1713542a0f9385a5d6f03e9e`。実装中の作業ツリーで実行したため、GitのHEADだけでは今回の全コードを表さない。私的な`summary.json`には集計時HEADと実行条件を残した。

| 内部モデル | 構成 | IO-KIND | FM-KIND |
|---|---|---|---|
| 12 | 日本版互換・FMなし | 6 | 0 |
| 13 | 日本版互換・内蔵FM | 6 | 1 |
| 14 | Mark III互換・FMなし | 7 | 0 |
| 15 | Mark III互換・FM Unit | 7 | 2 |

全構成NTSC、VDP-KIND3、BOOT-KIND3。日本版bit2セットでパッドを無効にすること、FM Unitのポートミラー、C-Syncカウンターの1行1加算、音声の保持・音量比などは採用した互換方針であり、新しく実機仕様が確定したという意味ではない。根拠と保留事項は[設計](MASTER_SYSTEM_COMPAT_DESIGN.md)、[FM資料](MASTER_SYSTEM_FM_IO_FACTS.md)、[I/O資料](MASTER_SYSTEM_IO_FACTS.md)を参照。

## 独立した境界期待値

実行コマンド：

```powershell
sigma emu/sega/tests/run-compat-io.fs
```

結果は`COMPAT-IO-DONE checks=383`、失敗なし。生成したメモリーだけを用い、ゲームROMは使っていない。内部の参照モデルから値を転記せず、次の契約値を直接期待値にした。

- 日本版の$3E/$3Fの正確なデコードと、$00～$3Fのほかの書込みを受け付けないこと。パッドの$C0/$C1・$DC/$DD、THの入力／出力方向、reset非押下の読戻し。
- 新しい日本版互換構成でbit2セットを受け付け、パッドが保持バスへ切り替わること。既存モデル11は引き続き`-4626`で拒否し、制御値を変更しないこと。
- Mark IIIの$3E/$3F無視、通常パッドと$DDの上位配線、reset入力に依存しないこと。
- 日本版FMの$F0/$F1/$F2の分離、6ビットの音源レジスター番号、制御の全4値、パッド無効時も$F2を読めること。
- 日本版カウンターの227／228T境界、同時刻の二重加算防止、4096回での折返し、bit11/7/3からD7/6/5への配置、フレーム末尾の時刻再基準化。
- FM Unitの$C0～$FF内の8組のミラー、offset0～3の占有とbit0だけの制御、offset4/5のパッド、CPU命令からの実際の読出し。
- 新構成でPALを拒否し、NTSCの実効時刻を変更しないこと。
- 固定したPSG保持値80、FM保持値7から、日本版の制御0/1/2/3がミックス値80/56/0/136になること。FM Unitでは80/56/80/56となり、bit1で独立したPSG制御をしないこと。

最後の数値は音声積分前の「8倍値」でのゲート期待値であり、実機のアナログ音量比を測定した結果ではない。YM2413単体や保存形式の広範な検証は、この383件と別の検証として記録する。

## 元ZIPによる起動・機種判定

対象は`roms/MasterSystemDemo/RetroRegen-SMS-Test-latest.zip`（0.1.11）と`TestSuite-SMS-0.36.zip`。`LOAD-GAME`へ元ZIPのパスを渡し、ROMを抽出・コピー・改変していない。`SAVE-STORE`や状態保存も呼んでいない。

| デモ | モデル12 | モデル13 | モデル14 | モデル15 |
|---|---|---|---|---|
| RetroRegen SYSTEM INFO | JAPAN、FM NONE | JAPAN、YM2413 FOUND | JAPAN、FM NONE | JAPAN、YM2413 FOUND |
| SMS Test Suite SYSTEM INFO | Master System、MediaEnable Yes | 同左、FM detected | Mark III、MediaEnable No | 同左、FM detected |

RetroRegenは各588フレーム、Suiteは各624フレームまで実行し、全8ケースでエラー0、表示192行。画面も目視した。Suiteの日本版互換構成では`unidentified BIOS found!`の表示がある。BIOSなしの初期状態を採用した構成での検出結果として残し、BIOSまで実機どおりに再現したとは扱わない。

旧モデル11ではSuiteのboot frame4、引数取得後PC `$2182`で`OUT ($3E),$AC`が既存のbit2保護に達し、次の$F2読出しへ進めなかった。新モデル12/13ではその書込みを受け付け、FM検査とSYSTEM INFOまで到達した。旧モデル11の制限自体は変更していない。この前後を区別し、「デモだから試験できない」という説明にはしない。

RetroRegenの検出処理は$3Fの地域判定と$F2の0/1書込・読戻しを通る。FM付きの13は上位にカウンターを含む値を返し、15はbit0の値を返す。いずれもROM画面がFMを検出した。FMなし構成で同じ機能を偽って検出する結果にはならなかった。

## 音階・打楽器の要求とPCM

RetroRegenのREADMEと画面に示された操作でSOUND TESTへ入り、FM SCALEとFM DRUMSを各モデル13/15で開始した。計測区間のPCMカウンターは各項目を開始する直前に消去し、起動画面のPSGジングルと分けた。音声デバイスは開いていない。

| ROM上の操作 | モデル | 音源レジスター書込数 | 非ゼロPCM標本／測定標本 | 絶対値の最大 |
|---|---|---|---|---|
| RetroRegen FM SCALE | 13 | 62 | 137647／413332 | 2042 |
| 同上 | 15 | 62 | 137647／413332 | 2042 |
| RetroRegen FM DRUMS | 13 | 40 | 40496／413332 | 4086 |
| 同上 | 15 | 40 | 40496／413332 | 4086 |
| Suite FM chip audio | 13 | 185 | 170685／201860 | 6693 |
| 同上 | 15 | 185 | 170685／201860 | 6693 |

RetroRegenの打楽器ではレジスター$0Eへの`$30/$28/$24/$22/$21`を記録し、5種類のキー要求が通ったことを確認した。音階・打楽器とも最後にリズム・出力制御を戻して項目一覧へ復帰した。これはROMからの要求とPCM生成を確認した結果であり、5音色を個別に試聴した結果ではない。

SuiteはAUDIO→FM chip audioへ移り、「A tune using the FM chip should be playing」の画面と非ゼロPCMを確認した。終了時の制御値は日本版が3、FM Unitが1で、後者はbit1を保持しない契約に沿う。PCMの件数・最大値が一致することだけから、全標本や音質が同一だとは判断しない。

## 計測記録と未確認

私的成果物はGit除外の`.work/mastersystem-compat/`内。`probe-common.fs`、各`retro-*`／`suite-*`の再現スクリプト・ログ・画面、`compat-io.log`、`summarize.py`、`summary.json`を置いた。ログはCPUのPORT-IN/OUTを元ハンドラーへ委譲しつつ、$3E/$3F/$F0/$F1/$F2と地域判定直後のDC/DDを記録する。PCは引数取得後、時刻はCPUのI/O入口で、SEGAハンドラーの実アクセスはその2T後である。

`summary.json`にはSigmaのパス・版・ハッシュ、元ZIPのハッシュ、各ケースの制御・音源レジスター書込、フレーム数とPCMの数値を保存した。画面・ROM・私的ログをGitへ登録しない。RetroRegenの完全な無変更ZIP以外の再配布制限も維持する。

本担当での未確認は、実機、実際の音声デバイスと試聴、音程・音色・音量比の実機比較、PAL、75本のゲームの再試験、全デモ項目である。その後メインが行った実窓・音声デバイスの確認は[統合結果](MASTER_SYSTEM_COMPAT_RESULT.md)に別記する。ROM画面上のPASS、FM detected、非ゼロPCMを、それらの合格へ広げない。
