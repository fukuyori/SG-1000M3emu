# 段階4：確認済みI/O・メモリー制御の基盤

以下はBOOT2基盤を追加した時点の記録。後続の[承認済み保持バス近似](MASTER_SYSTEM_BUS_RESULT.md)では、別構成9／10／11・BOOT3と保存形式4を追加している。ここでの形式3維持・未接続-4625という説明は内部6／7／8の基盤を指す。

2026-12-19、tque 3190、3231〜3233・3237〜3239。**段階4は未完了**。資料で確認できた制御を内部構成に実装し、未確定な読出しや制御は明示的な未対応エラーにした。実機プリセットは公開CLIでまだ選べない。[資料と相違点](MASTER_SYSTEM_IO_FACTS.md)、[実装前の設計](MASTER_SYSTEM_IO_STATE_DESIGN.md)を参照。

## 今回の実装

| 内部モデル | I/O種別 | VDP | 起動方針 |
|---|---|---|---|
| 0／4／5 | 従来互換2 | 従来どおり | BOOT0／1を維持 |
| 6 | 海外初期の制御実験3 | 追加マスク付き初期3 | BOOT2 |
| 7 | 海外後期の制御実験4 | 後期2 | BOOT2 |
| 8 | 日本版I/O実験5、FMなし | 追加マスク付き初期3 | BOOT2 |

BOOT2はカートリッジをBIOSなしで起動する合成初期化で、$3EとRAMの$C000を$A8、SPを$DFF0にする。すべてのBIOS終了状態や物理RAMの電源投入値を再現したものではない。モデル8を実機のFM内蔵日本版SMS対応とは呼ばない。公開のモデル名・選択検査は変更せず、予約名は従来どおり拒否する。

- SMSのポート処理を`emu/sega/io.fs`へ分離した。元のポートラッチをprofiles.fsへ移したが、保存部品の順序・大きさは維持した。
- 新構成では$3E bit6でカートリッジ、bit4で内部RAMを切断・再接続する。無効化でデータやバンクを消さず、書込は該当する駆動元の接続条件に従う。
- WRAMの書込とセガマッパーの$FFFC〜$FFFFの受信を分けた。内部RAMだけ無効でも、接続されたカートリッジのマッパーは受信する。カートリッジ無効ならマッパーの書込も受信しない。標準マッパーのslot CEを使うという[基板調査の回答](https://www.smspower.org/forums/6607-CartridgePinoutDiagram)を根拠とし、特殊周辺機器へ一般化しない。
- セガとCMの再マッピングを共通の接続条件へ通す。`MEMORY-REMAP`はBANKSを現在のMAPPERから作り直さず、`CART-RAM-USED`も変更しない。SHIFTの適用履歴と保存済みの来歴を維持する。
- 海外構成はパッドのミラー、TH読み戻し、初期機のreset入力を扱う。後期機と日本版はresetボタンを非押下とする。日本版は$3E／$3F書込をその番地だけ、パッド読出しを$C0／$C1・$DC／$DDだけとし、TH出力時の読み戻しは0にする。
- 海外構成でパッドを切断しても、VDP・PSG・V/Hカウンター・$3E/$3Fの制御は継続する。

## 未対応の境界

新構成の未接続メモリー、未使用I/O、切断されたパッド読出しは`UNSUPPORTED-OPEN-BUS`（-4625）で停止する。I/O一覧のSMS2=$FFと、カートリッジに依存して異なる値を得た実機報告に相違があるため、固定$FFや直前のPC、割り込み用BUS-BYTEを代用しない。

日本版$3E bit2は一般資料と一次報告の極性が相違する。モデル8でbit2をセットする書込は、ラッチやページ表を変更する前に`UNSUPPORTED-JP-IO-CONTROL`（-4626）で拒否する。BOOT2の接続済み初期方針を、その極性の実測結果とは呼ばない。bit2がセットされたモデル8の状態ファイルも、機械を初期化する前にBAD-STATEとして拒否する。

Mark IIIの$3E／$3F／$DD未使用ビット、未接続バスの再現、日本版bit2極性、実FM検出の完走は未完了。新しい実機プリセットを有効にする条件は満たしていない。FMなしのパッド無効読出しを任意の値に置き換えて「偽検出なし」と合格にはしていない。

## 状態保存

新しい可変状態を増やしていないため、形式3とPARTSの配置は変更していない。新構成は既存ヘッダーのモデル・I/O・VDP・FM・マッパー・RAM容量・BOOTで識別する。読込後は保存済みMEMORY-CONTROLとBANKSからページを再構築し、起動値$A8で上書きしない。旧v1／v2と、実際の段階3のv3モデル0／4／5の継続互換を確認した。

## 検証

Windows、PowerShell、PATH上のSigma 0.15.4。解決先とSHA-256は[段階3](MASTER_SYSTEM_STAGE3.md)と同じ。原ROM・`.sav`・私的ログはGitへ入れていない。

| 試験 | 結果 |
|---|---|
| `python emu/sega/tests/test_io.py` | 415項目、失敗0 |
| `python emu/sega/tests/test_io_state.py` | 168件、差異0 |
| `python emu/sega/tests/test_vdp_rom.py --model 7` | 15シナリオ、差異0 |
| `sigma emu/sega/tests/run-play.fs` | 335件、失敗0 |
| `sigma emu/sega/tests/run-vdp-height.fs` | 1508件、失敗0 |
| `python emu/sega/tests/test_vdp_boundaries.py` | 129ケース・3143値、差異0 |
| `sigma emu/sega/tests/run-mappers.fs` | 41件、失敗0 |
| `python emu/sega/tests/test_mapper_state.py` | 28件、差異0 |
| `python emu/sega/tests/test_state_compat.py` | 198件、差異0 |
| `python emu/sega/tests/test_cart.py (Get-Command sigma).Source` | 21件、差異0 |
| `python emu/sega/tests/test_state.py` | 164項目、欠落0 |
| `python emu/sega/tests/test_state_height.py` | 23シナリオ、失敗0 |
| `python emu/sega/tests/test_vdp_output.py` | 6シナリオ、失敗0 |
| `sigma emu/z80/tests/run.fs` | 61件、失敗0 |
| `compare_sega.py (Get-Command sigma).Source 64 1 6 PROFILE`、PROFILE＝0／4／5 | 各64本×6フレーム、差異0 |
| `sigma emu/sega/play.fs --help` | 公開選択肢・予約名の拒否方針を確認 |

I/O試験は全64低位書込番地の海外／日本差、TH方向・出力の独立期待値、reset、RAMとカートリッジの切断境界、セガ／CMのレジスター、内部RAM無効時のカートRAM保持、未対応エラー、RAM上／ROM上のCPU継続を確認した。

状態試験は新6／7／8のNTSCを中心に、マッパー1／2／3と各接続状態で全PARTSの復元・CPU継続を比較。日本版の拒否操作・不正保存値も検証した。`cb4e47a`の実コードで作ったv3のモデル0／4／5をNTSC／PALで同／別プロセスに戻し、全PARTSと8フレームの発音中PCMが一致する12件を含む。モデル7のPALを含む可視192／224／240行は、自作診断ROMの全画素と各8フレームの全PARTS・PCMで別途確認した。

新構成の実ゲーム長時間実行、実パッド・FM・実機、すべてのカートリッジ回路やI/Oの電気的挙動は検証していない。従来の実機試験記録を今回の結果へ混ぜない。

## 速度

同じPATHのSigmaで基準`cb4e47a`と今回のコードを交互・逐次に各2回。各回300フレーム準備後、600フレームを測定。元ZIPを直接参照した。

| 従来互換構成 | 基準平均→今回平均（ms／フレーム） | 処理時間差 |
|---|---|---|
| SG Zaxxon | 3.4708→3.4717 | ＋0.02％ |
| SMS Alex Kidd | 5.3300→5.3850 | ＋1.03％ |
| SMS Golden Axe | 5.9917→5.9650 | −0.45％ |
| PAL BTTF3 | 5.3517→5.3808 | ＋0.55％ |

この条件では大きな低下はなく、各2回の小差を測定の揺らぎと区別できない。自作224行ROMは旧モデル5が6.0286ms、新モデル7が6.0345msだった。後者は起動構成も異なる比較で、同一機種の速度差と解釈しない。実音・実入力を含む速度ではない。

## 次の判断

未接続バスをデジタルな保持モデルで近似するか、固定値で近似するか、未対応のまま他の独立作業を優先するかで、再現範囲・保存形式・CPU経路への影響が変わる。現在の制御基盤は判断後の実装に使える状態とし、段階4の完了や実機プリセット公開を宣言しない。詳細は[バスの再現方針案](MASTER_SYSTEM_BUS_PLAN.md)。
