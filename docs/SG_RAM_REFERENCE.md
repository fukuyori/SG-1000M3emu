# SG追加RAMの一次資料と互換契約

2026-12-19、作業3324。利用者が承認したSG追加RAM段階の仕様調査。対象はThe Castle（Japan、CRC `092F29D6`、32 KiB）とKing's Valley（Taiwan、CRC `223397A1`、32 KiB）。コードの転載・移植、ROM取得・抽出、実機／エミュレーター／コンパイラーの実行は行っていない。

採用方針は [SG_RAM_COMPAT.md](SG_RAM_COMPAT.md) に確定した。以下の調査段階の提案・未解決事項とは分け、実装契約は同書を参照する。

## 確認できた一次資料

### 台湾RAMアダプターと本体RAM

[Bock, 2012-02-13, Taiwan 8 KB RAM adapter](https://www.smspower.org/forums/13579-Taiwan8KBRAMAdapterForPlayingMSXPortsOnSG1000II) は、現物写真と対象ソフトのメモリー使用調査を掲載する。Type Aは2000–3FFFに8 KiB、C000以降に1 KiBを使い、Type BはC000以降に8 KiBを使うと区別する。ただし、Type AがC000側の本体RAMをそのまま残すという配線の説明は質問・仮説であり、基板配線の全確認結果ではない。

同じthreadのCharles MacDonaldによる2012-02-14投稿は、SG-IとSG-IIの複数基板のTMM2009AP（1K×8）と、SC-3000/HのMB8128（2K×8）を区別する。Bockも同日、MEKAが長年SGのRAMを誤設定していたことを認めている。従って管理DBや旧ソフトの「通常2 KiB」をSG実機の確定仕様として優先しない。

[honestbob, 2013-01-12, SG-1000 has 1KB of RAM, not 2KB](https://www.smspower.org/forums/14062-SG1000Has1KBOfRAMNot2KB) は、TMM2009AP搭載の実SG-IIでC000/C400へ異なる値を書いて1 KiB反復を確認し、実SC-3000で2 KiBを確認したと報告する。投稿本文と測定方法を確認した。2014年には別RAMチップのSG-II基板に関する投稿もあるため、この測定一件から全revisionを同一としない。

[セガ公式SG-1000紹介](https://www.sega.jp/history/hard/sg1000/) もRAM 1 KBを掲載する。これはSG-1000の公式容量情報であり、全SG-II基板改版のミラーを測定した資料ではない。

[King's Valleyの現物dump情報](https://www.smspower.org/Games/KingsValley-SG) は対象CRCと32 KiBを掲載し、SG/SCでDahJeeアダプターを必要とすると明記する。今回の方式は特定のSG本体の1 KiB構成を基準とするもので、SCをSGに読み替えるものではない。

### The Castle

[SMS PowerのThe Castle情報](https://www.smspower.org/Games/Castle-SG) は32 KiB ROM、8 KiB RAM、バッテリーなしを掲載する。[2020-01-05のembedded RAM調査thread](https://www.smspower.org/forums/17770-ConvertingSG1000GamesWithEmbeddedRamToSMS) も8000以降の8 KiBを説明するが、A000–BFFFの独立したread/write測定は掲載箇所から得られていない。

[ROM部品番号表](https://www.smspower.org/Development/ROMPartNumbers) によるThe Castleの基板は171-5382、ROMはMPR-10159。この基板のA13 decodeやRAM chip-enableを確定できる導通記録・回路図は、今回確認できた資料にはない。

[Nicole Express, 2023-06-04](https://nicole.express/2023/sg-1000-is-now-underwater.html) は、自作ROM基板でEXM2の0000–7FFFとEXM1の8000–BFFFを説明し、CastleをEXM1のRAM使用例に挙げる。しかし自作基板は追加RAMを対象外と明記し、Castle現物の配線を測っていない。**EXM1が16 KiB幅であることから、8 KiB SRAMが必ず2回反復すると断定できない。** A13を追加decodeする回路も理論上可能であり、実物の確認が必要である。

## 固定参照実装と相違

MAMEはcommit `ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359` の [rom.cpp](https://github.com/mamedev/mame/blob/ad5ea3d3b31e8d48cb6b6d3a73c96d843a761359/src/devices/bus/sega8/rom.cpp)、blob `6d7abd8338c7d3bf0f922223dae7320897c12fda`。file先頭のBSD-3-Clause、Fabio Priuliを確認済み。

指定MiSTerは `D:\home\source\vhdl\SMS_MiSTer`、HEAD `bb77fbd8deca57e384d276e0ddb0454ee0242d32`。`SMS.sv` のGPL-2.0-or-later表示を確認済み。対象は [memory_bus.vhd](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/memory_bus.vhd)、[system.vhd](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/system.vhd)、[memory_decode.vhd](https://github.com/MiSTer-devel/SMS_MiSTer/blob/bb77fbd8deca57e384d276e0ddb0454ee0242d32/rtl/memory_decode.vhd)。独立対照だけを行い、コードを当側へ移していない。

| 対象 | 固定MAME | 固定MiSTer | 一次資料との関係 |
| --- | --- | --- | --- |
| Castle追加RAM | 8000–9FFFの8 KiBのみread/write | 8000–FFFFを32 KiB RAMへ置換し、本体WRAMへのwriteを止める | 8 KiBという一次情報はMAMEと整合。MiSTerの32 KiB全置換はCastle8 KiBの正確な回路を示す根拠にならない |
| Castle上位 | A000–BFFFは32 KiB ROMの反復、C000以降は本体RAM | A000以降も独立した追加RAM | A000の一次測定がなく、どちらかを実機確定とはできない |
| Type A低位 | 2000–3FFFの8 KiBをread/write | 同じ8 KiB窓を別RAMへ置換 | 現物調査で報告された使用窓と一致 |
| Type A本体側 | C000–FFFFに1 KiB反復。追加1 KiBなのか本体RAMなのか注記で保留 | SG側のアドレス線は13ビットを通す | 1 KiB構成のSGを基準にすれば、MAME側の有効容量・ミラーが実SG-IIの測定と整合。物理RAMの所有まで同じとは主張しない |
| Type A ROM | RAM窓以外はROMサイズで反復 | linearなCPUアドレスでROMを読む | 対象32 KiBの上限外読出しは、当側の互換方針として別に固定する必要がある |

FBNeoの `src/burn/drv/sg1000/d_sg1000.cpp`、取得Git blob `c9e518d122674e003ca450fa7c8a632f350c83e1` は、Castleの8000–BFFFへ8 KiB RAMを2回反復する。[固定blob](https://api.github.com/repos/finalburnneo/FBNeo/git/blobs/c9e518d122674e003ca450fa7c8a632f350c83e1)。別実装の多数決で上位の実機仕様を確定せず、コード・表の転載や移植もしない。

## 採用できる最小契約案

旧SGの既定動作を変更せず、SG専用の手動方式として分離する。自動CRC判定・SC/SMSへの適用・BIOS動作の拡張は含めない。名前とIDの最終決定は実装担当が行う。

**台湾Type A案**は、0000–1FFFと4000–BFFFを固定ROM、2000–3FFFを独立8 KiB揮発RAM、C000–FFFFを従来SGの1 KiB WRAM反復とする。これで「本体RAMは1 KiB基準」を明示でき、DB15の2 KiB記述を根拠なく追加RAMへ変換しない。32 KiB対象ROMの8000–BFFFはMAMEに合わせたROM反復を互換方針として採れるが、現物decode確認済みとは呼ばない。

**Castle案**は、0000–7FFFの固定32 KiB ROM、8000–9FFFの独立8 KiB揮発RAM、C000–FFFFの従来SG 1 KiB WRAM反復までを確認済み情報と整合する基礎とする。A000–BFFFには未解消の差が残る。MAMEのROM反復を互換方針として選べば具体的に実装・試験できるが、8 KiB RAMの反復を実機仕様として否定することにもならない。この上位範囲を正式契約にする判断は、実装前にメイン担当へ報告して確定する。

どちらもRAM windowへのwriteだけを有効にし、ROMを書換えず、FFFC–FFFFも本体RAMの通常writeとする。バンク切替レジスターは設けない。初期RAMは当側の決定的なPOWER方針として消去する案であり、実機電源時の値と呼ばない。RESET保持はPOWER消去と区別する。

## 保存と検証の要件

- 追加8 KiBと本体WRAMを独立したbackingとして保存する。既存のCART-RAM／WRAM allocationを再利用できても、両者のaliasを作らない。
- 追加RAMは揮発で、`.sav` の自動読書きを有効化しない。`.state` は方式・有効容量・全有効RAMを保存する。既存形式を別方式へ黙って変換しない。
- 合成試験は各境界の内外、C000/C400の1 KiB反復、追加RAMと本体RAMの独立性、ROM非破壊、FFFC–FFFF通常write、POWER／RESET／SAVE／LOADを確認する。Castle上位について選んだ互換方針は独立した期待値にする。
- 対象CRCの元ROMでは起動・タイトル・入力後のプレイを分け、旧SGの比較も行う。実ゲームが上位未使用でも、未使用域の正確さを証明したとは扱わない。

## 結論と未解決

台湾Type Aは8 KiB低位窓と、1 KiB SG本体を基準にした契約を一次情報・実機測定と整合させられる。2 KiB全機種説を採用する必要はないが、別revisionの存在まで断定しない。

Castleは8 KiB容量を確認できた一方、A000–BFFFのdecodeは未解決。MAMEのROM反復、別実装のRAM反復、MiSTerの32 KiB全置換は区別し、推測で一つを実機仕様としない。実装を進めるには、明示したソフトウェア互換方針を選ぶか、171-5382の配線／現物read-write測定を追加する必要がある。今回の調査自身では実行検証を行っていない。

その後の採用決定は **MAMEによるソフトウェア互換方針**。mapper9 `sg-castle` はA000–BFFFでROMの2000–3FFFを参照し、mapper10 `sg-taiwan-a` は低位RAM窓以外で32 KiB ROMを反復する。両方式ともSG KIND0／MODEL0限定、ヘッダー除去後ROMを32,768バイトに限定、追加RAM8 KiBと本体WRAM1 KiBを独立させる。旧mapper0と自動判定は変更しない。これは未解決の物理decodeを解決済みに変更した決定ではなく、手動指定の互換動作を明文化したもの。保存・電源・不正指定の正規契約は [採用仕様](SG_RAM_COMPAT.md) に従う。
