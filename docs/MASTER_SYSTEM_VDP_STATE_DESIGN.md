# 3209 可変画面と状態移行の設計

更新：2026-12-19、この設計と内部モデル4／5を実装した。[結果と残件](MASTER_SYSTEM_STAGE3.md)を参照。以下は実装前の設計記録として残す。

仕様資料は[MASTER_SYSTEM_VDP_SPEC.md](MASTER_SYSTEM_VDP_SPEC.md)。2026-12-18、レモンが方針Aを選択：通常の192／224行とPAL240を先行、高さの途中変更は次フレーム反映という近似、NTSC240は未対応。以下は実装前の設計であり、この決定により実装済みになったわけではない。「ここで引き継ぎ」の指示によりコードには着手せず停止する。

2026-12-18。設計のみ。担当範囲のコード変更はしていない。

## 共有インターフェース

core担当と DISPLAY-LINES（192/224/240の実効表示行数）と PICTURE-BYTES（DISPLAY-LINES @ 256 *）を共有する案で合意した。PIXELSは最大256x240=61440バイトを確保する。

高さのフレーム先頭ラッチは承認されたプロジェクトの近似であり、実機のラッチ時刻と断定しない。NTSCの240行は表示・同期・フレーム長が未確定なので、通常の追加モードとして固定実装しない。高さ以外のレジスター更新の時刻は既存方式を維持する。

## 固定値の変更箇所

| 対象 | 現在の固定 | 変更案 |
|---|---|---|
| tms9918.fs | PIXELS 49152、VDP-NOWの192行、F-Tの193行 | 最大61440、DISPLAY-LINESで走査とイベント時刻を定める（core担当） |
| mode4.fs | 描画/カウンターの192/193、縦224wrap | coreの有効高さ・VDP別ロジックへ（core担当） |
| play.fs DRAW-PICTURE | GFX-INDEXED 256 192 | 256 DISPLAY-LINES @ |
| play.fs REAL-OPEN | GFX-INIT/窓サイズ192 | 初期DISPLAY-LINESを使用。実行中に高さが変わった場合の再初期化も必要 |
| state.fs PARTS | PIXELS49152 | 最大61440を保存、ラッチ値を追加。新形式3 |
| try.fs BEFORE/CHANGED | 49152 | 配列は最大、比較/コピーはPICTURE-BYTES。高さ変更時は旧BEFORE残部を消去する |
| try.fs/press.fs PPM | RGB配列147456、P6 256 192、49152ループ | 最大61440*3確保、有効高さを数値出力、有効画素だけ変換/出力 |
| state-try.fs RUNS | PIXELS49152 MIX | PICTURE-BYTES MIX。ただし状態の同一性はPARTS全体でも確認する |
| replay.fs | CR後PIXELS49152 PUT | プロトコルに有効高さを追加しPICTURE-BYTES PUT。Pythonと同時変更 |
| sega_model.py | picture256*192、drawn<192、counter192/193 | main担当の独立モデルで有効高さとVDP別モードを扱う |
| compare_sega.py | 49152で画素/音声を分離、frame境界でoffset加算 | replayの高さを読み、256*heightで画素/音声を分離。ROM容量49152の使用は変更しない |

sega.fsの192はI/Oポート境界やMAP-ROMのページ数でも使う。これらを表示高さとして置換しない。test_cart.pyの49152もROM容量なので維持する。

## ホスト表示

画面の高さ変更を検出するHOST側変数（最後にホストへ設定した高さ）を持ち、フレーム表示前に必要な場合だけ再設定する。これは機械状態ではなく保存対象外。GFX-INITの再実行時のウィンドウ存続・音・OLD-TARGET保護を試験する。固定192のS-HOST/HEADLESS経路はPICTURE-BYTES経由で影響を確認する。

## 状態形式

- v1: 10byte magic + 6cells header + 固定旧body。
- v2: 10byte magic + 13cells header + 同じ固定旧body。
- v3: headerはv2と同じ13cellsでversion3、bodyは最大PIXELS61440と新しい表示ラッチ等を含む新PARTS。
- 現V1-PARTSの固定表をlegacy bodyとしてv1/v2の両方で使う。新PARTSのサイズを旧ファイルの読込サイズに流用しない。
- V2-STATE-SIZEは13cellヘッダー+legacy body。現在のSTATE-SIZE（新body）とは別に定義する。
- STATE-BYTESはv1/v2/v3の各既知サイズだけをメモリーへ読み、HEADER?でversionと実サイズの組み合わせを照合する。新しいバッファーは三者の最大値を確保する。
- v1は従来どおりPROFILE-LEGACY?のみ受理（SG/SC/compat＋Sega）。
- v2は7属性の照合を維持し、phase2で実在したMODEL0、IO0/1/2、VDP0/1、FM0、mapper0/1/2/3、容量/BOOTの有効な組み合わせで受理する。CM2/3をv1用predicateで誤拒否しない。
- v2のheaderをVDP2へ改ざんしても、late構成を表現できる旧bodyとは扱わない。旧形式で許可する構成を別predicateで確認する。
- v3は現構成の7属性を照合。実行中の表示高さはbody内のラッチで復元し、ヘッダーのVDP型と混同しない。

## 移行の適用順

ファイルの長さ・magic・version・cell幅・ROM・構成を検証し終えるまでは機械を変更しない。読込用サイズ等の一時変数は機械状態に含めない。

検証後にMACHINE-START、v1/v2ならlegacy bodyコピー、新しいラッチを旧構成の規定値192へ初期化、PIXELS末尾（192行より下）を0で埋める。v3なら新PARTSを戻す。最後にMAP-SLOTS/STOP-UPDATEとホスト表示再設定を行う。

追加ラッチに機械の時刻や走査状態がある場合、旧形式でlateを許可しないため旧VDPから192行の規定値を作れる。ただし既存の保存済み時刻・NEXT-LINE・LCをpower-on値で上書きしない。移行後の新PARTS生バイトは旧版dumpとサイズが違うため、旧共通部分と実行継続の画面/音/CPU等を比較する。

## 内部lateモデルとCLIの境界

CLIのMODEL-CHECKはcompat0だけ許可するままにする。runtimeのPROFILES-APPLYには別の内部設定検査を置き、MODEL-ID5を実験構成として許可する案。LOAD-GAME後、内部テストが5 MODEL-ID !してMACHINE-STARTする。

内部5はIO-KIND2（現export互換）、VDP-KIND2、FM0、BOOT-KIND1（実験VDP）を導出する案。BOOT1で、将来の実機SMS2を完成させた構成と状態ファイルの識別を分ける。既存mapper1/2/3は維持する。

CLIの--model sms-export-lateは引き続き未実装で拒否する。MODEL-NAMEの5という番号を認識することと、CLIで実機プリセットとして受け入れることを分離する。内部5の状態復元ではPROFILES-APPLYが5/VDP2/BOOT1を再導出でき、VDP1へ戻らないことを試験する。

この実験構成のID/BOOT分離はmainの最終判断事項。実機I/O・起動状態が未実装のまま、海外後期機対応済みと表示しない。

メインレビュー後の互換性案：従来のVDP-KIND1は省略を含む現在の描画を維持し、追加マスクを正しく適用する実機early用をVDP-KIND3として分ける。内部実験profile4はVDP3、profile5はVDP2、両方BOOT1とする。これはエミュレーターの設定識別であり、実在するチップが3種類あるという意味ではない。既存の公開CLIではcompatだけを維持する。

## 必須試験

- v1旧fixture（c2e3f57）をSG/SC/SMS、NTSC/PALで継続一致。
- v2のphase2 fixtureをSega/CM/CMramで生成し、同/新プロセスの継続一致。.savの保護も継続。
- v3の192/224/240有効構成で同/新プロセスの保存復元一致、画面末尾・ラッチの保存漏れを検出。
- v1/v2からlateへの読込拒否、headerの各属性/長さ/version/magic破損拒否、拒否後の機械・.sav不変。
- try/pressのPPMヘッダー・実データ長が高さと一致、replayとcompareのバイナリー境界が一致。
- 実窓の高さ変更と状態復元時の再表示。ヘッドレスだけの試験を実窓確認としない。
