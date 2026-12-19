# 追加マッパーの参照記録

確認日: 2026-12-19。作業3293。調査のみで、実装・ROM実行・実機測定はこの作業では行っていない。

## 参照範囲とライセンス

利用者指定の `D:\home\source\vhdl\SMS_MiSTer` を参照した。固定HEADは `bb77fbd8deca57e384d276e0ddb0454ee0242d32`、originは `MiSTer-devel/SMS_MiSTer`。`SMS.sv` 冒頭にSorgeligの著作権表示とGPL-2.0-or-laterの条件がある。今回の `mapper_ctrl.vhd`、`mapper_detect.vhd`、`memory_decode.vhd` 冒頭には個別のライセンス表示がない。MITとして扱わず、比較資料として読み取った。コードの転載・移植は行っていない。

- [SMS.sv 固定版](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/SMS.sv)
- [mapper_ctrl.vhd 固定版](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/mapper_ctrl.vhd): 書き込み先、バンクレジスター、初期化。
- [memory_decode.vhd 固定版](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/memory_decode.vhd): CPU窓からROMアドレスへの変換。
- [mapper_detect.vhd 固定版](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/mapper_detect.vhd): CRC・命令列などによる選択。検出条件はカートリッジの電気的仕様と区別する。
- [io.vhd 固定版](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/io.vhd)、[system.vhd 固定版](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/system.vhd): SC用ポート・RAM・読出し反転の接続。

SMS Powerの資料は現物調査の投稿と仕様説明を参照した。投稿に併記された他エミュレーターのパッチは実装根拠に使っていない。添付ROMやBIOSも取得していない。他実装との一致は実機精度の証明ではない。

## MSX / Zemina / Nemesis

以下の書き込み配置はMiSTerと [SMS Power Mappers](https://www.smspower.org/Development/Mappers) が一致する。ページ番号の単位は8 KiB、レジスター値は8ビット。

| CPU書込先 | 切り替えるCPU窓 | MiSTerのreset値 |
| --- | --- | --- |
| `$0000` | `$8000–$9FFF` | 2 |
| `$0001` | `$A000–$BFFF` | 3 |
| `$0002` | `$4000–$5FFF` | 0 |
| `$0003` | `$6000–$7FFF` | 1 |

通常のMSX/Zeminaでは `$0000–$1FFF` はROMページ0、`$2000–$3FFF` はページ1に固定する。したがってMiSTerの初期6窓は `0,1,0,1,2,3`。この初期値は参照実装の方針であり、上記SMS Powerページは電源投入時レジスター値を規定していない。

MiSTerの書込decodeは `$0000–$0003` の完全一致であり、`$0100/$0200/$0300` を同じレジスターとして扱わない。Sega方式の先頭1 KiB固定という例外も、この8 KiB方式の可変窓にはない。

Nemesis Iは最初の8 KiB窓だけをROM末尾ページへ固定し、残りは同じ配置。MiSTerでは末尾8 KiBのCRC16が `$EE05` の場合に選択する。手動Zemina指定では先頭ページ0を使う。Super Boy IIIにNemesis Iの例外が必要だという証拠はない。

MiSTerの自動Zemina判定には、先頭32 KiB中の特定書込命令列の数、ROM容量、プラットフォームなどの条件がある。命令境界を完全に解析する仕組みではなく、ハードウェア仕様やROMの方式を確定する証拠としてそのまま採用しない。

## その他のMiSTer実装

以下は固定版ソースの観察結果。すべてが現75本に必要だと確認したわけではない。

| 方式 | decode・幅 | 初期配置／注意 |
| --- | --- | --- |
| Korean | `$A000` の値で `$8000–$BFFF` の16 KiBバンクを選択 | 通常経路では初期16 KiBバンク0,1,2。MiSTerには直前read先がA000なら切替を抑えるanti-LDIR処理がある。これは参照実装の互換処理で、電気的decodeの根拠にしない |
| Janggun | `$4000/$6000/$8000/$A000` が各8 KiB窓。値の下位6ビットがページ、bit7が読出しビット順反転 | 最初の16 KiBは固定。可変4窓は初期2,3,4,5で反転なし |
| Janggunの16 KiB操作 | `$FFFE/$FFFF` の下位5ビットから偶数・奇数8 KiBページ対を作る | MiSTerではbit6 **またはbit7**で両窓の反転を指定。反転はビット順でありXORではない。FFFE/FFFFへの通常RAM書込との重なりを別途維持する必要がある |
| 4-PAK All Action | `$3FFE/$7FFF/$BFFF` の3レジスター、各窓16 KiB | bank0=reg0、bank1=reg1、bank2=`((reg0 & $30) << 0) + reg2` の8ビット結果。先頭1 KiB固定なし。3FFEへの初回writeによる自動選択は検出上の方針 |
| Dahjee A | ROMはlinear、`$2000–$3FFF` を拡張RAMとして扱う別経路 | その領域へのwriteを観測する検出もあるが、任意の2000書込をDahjeeと判定できるわけではない |
| SC Survivors multicart | 有効時のOUT `$E0–$FF`、32 KiBスロット | latch初期FF。通常はbit6とbit4..0をページ番号へ、Megacartはbit7も使用。今回の韓国multicartにこの方式を適用する根拠はない |

JanggunのCRC選択値は `$192949D5`。現inventoryにこのCRCの必要性は確認していない。MiSTerのJanggun専用経路には `$FFFD` 操作がない。

## 現在の75本との照合

容量・CRCは `.work/mastersystem-stage0/rom-inventory.json`、実行観察は [ROM監査](MASTER_SYSTEM_ROM_AUDIT.md) とメイン担当3292からの報告に基づく。この作業自身ではROMを実行していない。

| ROM / CRC32 | 確認できた根拠 | 現時点の範囲 |
| --- | --- | --- |
| Super Boy III / `9195C34C` / 128 KiB | 0002=0、0003=1、0000=1などの実行write。SMS Powerの同名dump CRCと一致 | 通常MSX/Zeminaが実装候補。上の4レジスター配置で試験し、画面到達と継続動作を別途確認する。Nemesis例外は採用しない |
| 128 Hap / `BA5EC0E3` / 1 MiB | 0000=42、2000=1F。現物調査者の確定dump SHA256もinventoryと一致 | 下記の専用XOR方式。MiSTerのZemina/Korean/Dahjee経路へまとめない |
| Super 75 in 1 / `660BF6EC` / 1 MiB | 初期0000/0100/0200/0300=1。メイン担当の選択後ログは0100=10、0300=11、0000=12、0200=13（16進） | 0100が4000窓を選ぶ8 KiBレジスターであることは一次dump記録でも確認。他3窓の割当、decode範囲、初期値は未確定。通常Zeminaの単なるミラーとは断定しない |
| Super 125 in 1 / `EB7790DE` / 2 MiB | 現在の1 MiBロード上限外。同シリーズの存在とCRCは一次公開記録で照合 | 容量拡張だけで起動可能としない。75 in 1と同じ方式の最終確定にはレジスターとデータ窓の確認が必要 |
| 11 Hap Gam-Boy / `4342DB9D` / 512 KiB | メイン担当1000フレームでDF=92、DE=2..6の反復。公開dump CRC一致 | この出力だけでbank指定とは確定しない。2000型の独立方式として扱われる資料はあるが、詳細decodeと初期値は未確定 |

75 in 1の現物dump記録は [Bock, Dumping Logs 2021/01, 2021-02-27](https://www.smspower.org/forums/8087-DumpingLogs?start=100)。対象CRCについて0100へ8 KiBページを指定して4000から読み出した、と記録される。

[2023-09-09の公開報告](https://www.smspower.org/forums/19789-KoreanSMSMulticartsGalore3) は128 Hap・11 Hap・Super 75 in 1等を新しい基板／マッパー群として紹介する。[CRC一覧の投稿](https://www.smspower.org/forums/19135-DownloadableDatabaseOfSMSGames) には75/125と128 Hapを異なるmapper番号で扱う記録があるが、番号は資料内の実装固有IDなので本プロジェクトのIDには転用しない。

## 128 Hapの現物調査で確定した範囲

出典: [bsittler, Dumping Korean 128-in-1, 2020-04-13](https://www.smspower.org/forums/17902-DumpingKorean128128In1CartridgeLikelyPirateMissingOriginalLabel)。最終dumpのSHA256は `d398fff1599211711d037a073db02b131c7d00bbdd13e64abbd816545c3b4dee`。以下は同日のハードウェア調査報告の要約で、後続のエミュレーターパッチは根拠に使っていない。

- MPRは8ビット。`(address & $6000) == $2000`、すなわち2000–3FFFとA000–BFFFのwriteが同じレジスターを更新する。6000は別名ではない。
- 4000/6000/8000/A000の各8 KiB窓は、それぞれMPRと1F/1E/1D/1CのXORで選ぶ。
- 先頭2窓の固定ページについて01:23投稿の表は1F、02:30の追記は**logical page00**と記す。確定dumpの並びに合わせる際は後者を優先し、両窓の実データを独立に確認する。
- 電源時MPR=7F相当は「よく観察される」だけで保証されない。0000書込後の安定化も報告されるが、正確なレジスター効果は不明。調査個体の不安定readを一般仕様として模倣しない。

## DE/DFと追加検証の境界

指定MiSTerでは、SC-3000/SK-1100が有効な場合にC0–DFのPPI経路がある。DEはport C、DFのbit7=0時にport Cの個別ビットを更新する。DF=92はそのビット操作に当たらない。通常SMSではこのSC経路は有効にならず、別のSC multicartはE0–FFを使う。したがって11 HapのDE/DFを見てSCやSurvivors mapperを採用する根拠はない。

優先して実装・検証できる候補は通常MSX/Zemina。128 Hap、75/125 in 1、11 Hapは別タスクで方式を分離し、起動直後だけでなく選択操作後のwriteと対応するROM窓を確認する。現75本にNemesis I・Janggun・4-PAKが必要だとは、この調査から確認できていない。
