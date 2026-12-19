# SG用追加RAMの仕様と対応範囲

2026-12-19追記：SMS段階6と配布スクリプトの完了後、レモンの「推奨で」により、この2方式を**別の追加段階**として実装することが承認された。以後の採用値・互換方針は [SG_RAM_COMPAT.md](SG_RAM_COMPAT.md)、新しい一次資料の照合は [SG_RAM_REFERENCE.md](SG_RAM_REFERENCE.md) を参照。以下は承認前の調査・範囲案であり、実装待ちの判断事項として再提示しない。

2026-12-19、読み取り調査。実装・ROM実行・新規ネット取得は行っていない。対象は現inventoryのThe Castle（Japan、32 KiB、CRC `092F29D6`）とKing's Valley（Taiwan、32 KiB、CRC `223397A1`）。カートリッジの方式と、本体のRAM容量・ミラーを別々に扱う。

## 現行設定との差

現行 `emu/sega/sega.fs` のSGはC000–FFFFに1 KiBのWRAMを反復し、32 KiB以下のROMでは8000–BFFFへ16 KiBの揮発CART-RAMを置く。両対象ROMは32 KiBなのでこの経路に入る。これは現在の互換方針で、対象カートリッジ固有の回路を確定した値ではない。

メイン担当のdump管理データ照合ではCastleは追加RAM方式、台湾King's ValleyはType A相当の拡張方式として登録されている。ただし方式番号はデータベース固有の分類で、同じ番号が正確な回路の全仕様を表すとは限らない。既存SGの一律RAM設定が偶然ゲームを起動できる場合も、容量・ミラー・ROMの可視範囲まで正しいことにはならない。

## 読み取った参照と矛盾

MAMEは固定commit `ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359` の [rom.cpp](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/src/devices/bus/sega8/rom.cpp)、blob `6d7abd8338c7d3bf0f922223dae7320897c12fda`。対象file冒頭のBSD-3-Clause／Fabio Priuliを確認済み。指定MiSTerはHEAD `bb77fbd8deca57e384d276e0ddb0454ee0242d32`、`SMS.sv` がGPL-2.0-or-laterを示す。どちらも比較だけを行い、コード転載・移植はしていない。参照実装との一致は実機測定とは異なる。

| 項目 | 固定MAME | 指定MiSTer | 確定できる範囲／未確定 |
| --- | --- | --- | --- |
| Castleの追加RAM | 8000–9FFFの8 KiBをread/write | `mapper_castle` で8000–FFFF全域を32 KiBのRAMへ置換し、本体WRAMへのwriteを止める | 8000–9FFFに追加RAMがある点は一致。容量・上位領域は不一致なのでMiSTer全体をそのまま仕様にしない |
| CastleのROM | 追加RAM以外のカートリッジ領域はROMサイズで反復 | 8000以降はROM読出しを抑制 | 32 KiB ROMの0000–7FFF固定は実装上整合。A000–BFFFのROMミラー／空き／RAMは一次資料で再確認が必要 |
| Type Aの低位追加RAM | 2000–3FFFの8 KiBをread/write、他のカートリッジ窓はROMサイズで反復 | 同じ8 KiB窓を別RAMへ置換。ROMはlinearなCPUアドレスを使う | 8 KiB窓の位置は一致。サイズ外ROMの反復条件まで同一ではない |
| Type AのC000以降 | 別領域の1 KiBをFFFFまで反復。注記に本体RAMとの重なりを疑問として残す | SG側のWRAMアドレスは13ビットを通し、Type Aだけの2 KiBミラー処理はない | メイン担当の管理データの「2 KiB」とも一致しない。合計RAM容量から独立性・ミラーを推測しない |
| bank制御 | 対象の専用writeはRAMのみで、ROM bank registerを持たない | Castle/Type Aはmapper書込処理を止める | SegaのFFFC–FFFFをbank制御にせず、該当する本体／追加RAMの通常writeとする構成は対照できる |

MiSTerの根拠は [memory_bus.vhd](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/memory_bus.vhd) のRAM選択・ROM読出し抑制、[system.vhd](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/system.vhd) のRAMアドレス、[memory_decode.vhd](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/memory_decode.vhd) のType A linear経路。検出用コメントにCastle 8 KiBとあっても、実際のバス接続は32 KiBを選ぶため、コメントだけを結論にしない。

## 追加対応を選ぶ場合の構成案

旧SGの既定動作は維持し、明示指定した対象カートリッジだけを別方式にする。名前の候補は `sg-castle` と `sg-taiwan-a`。名称・IDは未決定で、本書では割り当てない。通常SG上でのカートリッジ／拡張指定とし、SCやSMSのmachine profileを流用しない。WRAM容量が方式で変わる場合は、その有効容量・ミラーも設定識別に含める。

- Castleは追加8 KiB窓と通常本体WRAMを分ける。A000–BFFFの扱いが未確定のまま「実機仕様」として正式化しない。MAMEのROM反復を選ぶなら、その範囲はソフトウェア互換方針と明記する。
- 台湾Type Aは2000–3FFFの追加8 KiBと、本体側C000以降の有効容量を分ける。2 KiB案、MAMEの1 KiB案を隠して一つにしない。現物仕様が未取得でも、明示的な互換方針を選んで合成試験する道はある。
- どちらも揮発RAMと扱う案で、バッテリー保存があるという根拠は得ていない。自動的に `.sav` を読み書きしない。SAVE-STOREの既存Sega専用条件を広げない。
- `.state` は追加RAM、WRAM、有効容量、方式を一緒に保存する。既存backing storeを再利用できる可能性はあるが、旧stateを別方式へ黙って読み替えない。POWER時の初期化とRESET時の保持は別仕様として決める。
- ROMの内容を変更せず、両ROMのCRCを対応設定の根拠として記録する。自動判定は別判断にし、最初は手動指定で旧SGへの影響を避ける。

検証対象は各RAM窓の両端と直外、反復周期、本体RAMとの独立性、ROM非破壊、FFFC–FFFFが通常RAMwriteとして扱われること、POWER/SAVE/LOADでの保持、旧SG回帰。実ROMは起動・タイトル・操作後のプレイを分ける。本調査ではこれらを実行済みとはしていない。

## 対応範囲の判断

[現計画](MASTER_SYSTEM_PLAN.md) の「範囲」は特殊カートリッジを別段階に分けると明記する。段階6には現対象ROMの方式調査が含まれる一方、全ROMの実機互換を暗黙に保証する完了条件ではない。したがって調査結果と既存SGでの動作範囲を記録する作業は現範囲で進められるが、この2本のために新しいSG追加RAM方式を実装することは、特殊カートリッジ対応を今回へ含める判断になる。

レモンへ確認する候補は次の二つ。**推奨はA**。

- **A: 特殊カートリッジの別段階を維持する。** 今回の75本監査ではこの2本のRAM構成に未対応・未確定があることを明記する。現在承認済みのmulticart実装と監査を完了し、一次資料／互換方針の選択と追加RAM実装を次段階にする。
- **B: この2方式を今回の追加対象にする。** 旧SGを保ち、手動指定の専用方式を追加する。先に容量・ミラーの矛盾を一次資料または明示的な互換方針で解消し、状態保存・CLI・回帰試験まで含める。ゲーム起動だけで完了とはしない。

すでに今回の特殊カートリッジ実装まで明示承認された文脈があれば、同じ範囲を重ねて確認する必要はない。最終的な質問要否はメイン担当が直近の利用者指示と照合する。本書の調査を根拠に新実装へ自動で進めない。

## 一次資料の不足

本調査では新たなネット取得を行っていない。追加確認の入口は既存承認済みの [SMS Power Memory Map](https://www.smspower.org/Development/MemoryMap)、[Mappers](https://www.smspower.org/Development/Mappers)、[ゲーム一覧](https://www.smspower.org/Games/All)。必要なのはCastleの実基板・RAM decode、台湾Type A拡張のC000側容量と配線についての現物調査または公式資料である。URLを示しただけで内容確認済みとは扱わない。
