# Phase 1 · LinuxでのHIDAPI検証

[English](HIDAPI.md)

PIXYの検出、モードとジェスチャー設定の取得、追尾の切替と復元に成功しました。OSCサービスは従来の実装のままです。

## 再現手順

[日本語README](README.ja.md) の手順でアクセス権を設定し、server.py などほかの制御ソフトを停止します。PIXYを1台接続し、仮想環境を有効にして実行します。

```sh
python -m pip install -r requirements-hidapi.txt
python hidapi_probe.py
python hidapi_probe.py --compare
```

通常は設定を読み取るだけです。--compare はLinux専用で、従来の実装と対象デバイスおよび取得値を照合します。

書き込み試験ではモーターの可動域を確保し、別アプリでPIXYの映像を取得し続けてください。

```sh
python hidapi_probe.py --compare --toggle
```

追尾を反転し、照合失敗時も元の状態への復元を試みます。待機中とプライバシーモード中は切り替えません。切断や強制終了の際は復元できない場合があります。映像停止後に --compare だけで再実行すると待機状態を確認できます。

## 結果

Ubuntu 26.04 VM、USBパススルー、PIXY 328f:00c0、CPython 3.14 x86-64、hidapi 0.16.0 を使用しました。Linux版のパッケージに含まれる hidraw 拡張を選択し、既存のアクセス権で動作しました。従来のファイル直接操作とHIDAPIは、同じLinuxカーネルドライバーを使います。

| 段階 | HIDAPI | 従来のhidraw | ジェスチャー（両方） |
|---|---|---|---|
| 映像取得前 | 3 待機 | 3 待機 | ON |
| 映像取得中 | 0 通常 | 0 通常 | ON |
| 追尾開始 | 1 追尾 | 1 追尾 | ON |
| 復元後 | 0 通常 | 0 通常 | ON |
| 映像停止後 | 3 待機 | 3 待機 | ON |

OpenCVで映像を取得し、保存せずに試験しました。映像取得中の3段階を3回繰り返し、前後の待機を含む全11時点で両方式の値が一致しました。変更した設定は追尾のみです。人物への追従精度は評価していません。

次はWindowsで --compare を付けずに読み取りから試します。複数のHID候補が見つかると停止する設計です。Windowsでの実機動作、OBSとの併用、WindowsのUVC制御は未検証です。
