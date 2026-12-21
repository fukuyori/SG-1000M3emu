# 段階3：提供試験ROMとCPU経由の表示・保存検証

## 2026-12-21：Micro Machinesの動作確認

所有ROM `roms/MasterSystem/Micro-Machines_SEGA-Master-System_EN/Micro Machines (1993)(Codemasters)/Micro Machines (1993)(Codemasters).bin`（262144 bytes）を、後期VDP（内部モデル5）・Codemastersマッパー・PAL構成で起動した。レモンが「動作した」と確認した。

最初はロクがマッパー番号を1（セガ標準）と誤指定し、紫一色の画面になった。以下のとおり名前からCodemastersの番号2を選んで起動し直した。ROMの変更・コピーは行っていない。

リポジトリのルートからPowerShellで実行する。

```powershell
sigma emu/sega/play.fs -e 'ALSO SEGA CHOICES-RESET 2 CHOOSE-KIND S" codemasters" MAPPER-NAME CHOOSE-MAPPER TRUE PAL? ! S" roms/MasterSystem/Micro-Machines_SEGA-Master-System_EN/Micro Machines (1993)(Codemasters)/Micro Machines (1993)(Codemasters).bin" LOAD-GAME 5 MODEL-ID ! MACHINE-START PLAY-RUN BYE'
```

`.bin`は機種の明示指定で読み込める。内部モデル5は通常の`--model`では指定できず、読み込み後に`MODEL-ID`を設定してから`MACHINE-START`する。

既存の診断ROMによる224行の全画素比較・保存復元の検証と今回の動作確認を合わせて、レモンと224行モードの動作確認を終了とした。Micro Machinesの実行中の表示行数は取得していないため、同作で224行を実測したとは扱わない。以下の2026-12-19の記録は、その時点での検証範囲である。

2026-12-19、tque 3223〜3226。[段階3](MASTER_SYSTEM_STAGE3.md)の追加検証。PowerShellからPATHのSigma 0.15.4を使用し、元ZIPを直接読んだ。第三者ROMのコピー・抽出保存・変更・Git登録はせず、`.sav`への書込も行っていない。私的ログ・画像は`.work/mastersystem-stage3/`。

## RetroRegen SMS Test 0.1.11

内部モデル5でNTSC／PALを確認した。

- 起動後のVDP識別で、frame 302の書込が224行を要求し、frame 304時点の実効・要求高さ224を確認。R0=6、R1=176で、表示許可ビットは0。224行は2フレーム続き、その後192へ戻った。224行の画素57344個はすべて0だった。
- この実ROMの224行状態を保存し、その後20フレームの全保存部品とPCMを、通常継続・同じプロセスでの復元・新しいプロセスでの復元で比較した。NTSC／PALとも一致。
- Automatic TestsのCPU・カートリッジ・VDP時刻・割り込み・スプライト・RAM・VRAMが画面上ですべてPASS。
- Graphics Stressの64スプライトとラスタースクロールを各600フレーム以上進めた。両方式の画面でBAD FRAMES 0を確認。実画面の時間方向の見え方を合格とした結果ではない。
- 従来モデル0と追加マスク付き初期モデル4もNTSC／PALで各1008フレーム確認。192行のまま、System Infoでは315-5124、モデル5では315-5246と分類され、基本の自動試験はPASSだった。これらはROMの判定結果で、実機プリセットの完成を示さない。

再実行可能な試験コードを追加した。第三者ROMは同梱しない。

```powershell
python emu/sega/tests/test_retroregen_state.py PATH/TO/RetroRegen-SMS-Test-latest.zip
```

結果：4通りの復元継続、各20フレームの全PARTSとPCM、差異0。状態・ダンプは一時ディレクトリに置き、元ZIP横の`.sav`／`.state`の内容と有無が変わらないことも確認する。**表示を消した224行切替の試験であり、224行の可視ゲーム場面ではない。**

## SMS Test Suite 0.36

内部モデル5でVideo Testsの9項目をNTSC／PALそれぞれ216フレームずつ表示し、18画像を確認した。PLUGE、カラーバー、色にじみ、格子、縞／チェック、色の全面表示、円、影、縞スプライト。全フレーム192行で、224／240行への要求はログにない。

提供ROMのメニューでは6番目がFine scrollsと表示されるが、[作者のv0.36説明](https://github.com/sverx/SMSTestSuite/blob/v0.36/README.md)では同位置がFull colorsである。版表示だけで同一ビルドとは断定せず、操作を実ROMで確認した。ボタン1を4回押すと、両方式とも白→赤→緑→青→白となり、画素・CRAMの値も63→3→12→48→63で一致した。

最初に観測した白画面は、現行モデル0／4／5と変更前c40027aの8条件で同一画像だった。色切替の操作確認によって白画面から先へ進めた。作者のソースは調査のみで、コードは取り込んでいない。

Striped spriteは右入力6フレームで右へ移動した。Drop Shadowでは連続画像の黒い図形に変化を確認したが、正確なフレーム位相や実画面の影の見え方は未確認。全項目合格や可視224／240行の証拠にはしない。

## SMSmemtest v0.40／Color & Switch Test

| ROM | NTSC／PALで確認した結果 |
|---|---|
| SMSmemtest | システムRAM、VRAM、カートリッジSRAMバンク0・1の画面上の試験項目がすべて緑のOKとなり、各完了表示を確認 |
| Color & Switch | カラーバーと入力表示。上＋ボタン1を保持すると対応する1Pの2か所の表示が変わり、解除すると戻る |

両方とも内部モデル5、192行のまま。色校正、実パッド・ガン・音声の確認ではない。SRAM試験はエミュレートしたRAMに対する書込で、`SAVE-STORE`を呼ばず、ディスクの`.sav`には書いていない。

`CosmicSpacehead-SMS.zip`と`ExcellentDizzyCollection-GG.zip`はVGM音楽パッケージで、実行用ROMを含まない。4 MiB Everdrive試験は現上限1 MiBの対象外のまま。これらを表示試験の成功例へ数えない。

## オリジナルの診断ROMによる可視224／240行

提供ROMで不足する継続描画は、自作の診断ROMで検証した。`test_vdp_rom.py`がZ80コードとデータから32 KiBのROMを生成する。既存ROMや第三者のコード・画像を取り込んだものではない。

Z80のOUT命令でVDP・VRAM・CRAMを設定し、画面全体に8ドット単位の四色パターンを表示する。Y=$D0のスプライトは192行では終端、224／240行では209〜216行に表示される。Python側で全画素の期待値を別に作り、NTSC192／224、PAL192／224／240の全画素を比較した。さらに各8フレームの全PARTSとPCMを通常継続・同／別プロセスの状態復元で比較し、**15シナリオ、差異0**。224／240行のPNGも目視確認した。

```powershell
python emu/sega/tests/test_vdp_rom.py
# 生成した診断ROM・画像・トレースを手元へ残す場合（Git除外先）
python emu/sega/tests/test_vdp_rom.py --output .work/mastersystem-stage3/generated-vdp-roms
```

これにより、直接VRAMを設定する境界試験に加え、ROMロード→CPU→ポート→可視224／240行→状態保存・復元の経路を確認した。**市販ゲームの224行場面、実機との厳密な比較、実音・実入力、全75本の長時間実行は未確認のまま**。段階3の試験は、提供ROMによる切替・診断とオリジナル診断ROMによる継続描画を組み合わせたものとして完了を記録する。
