# Maintainer: Helwan Linux team
# Builds from the files next to this PKGBUILD (no git clone needed).
pkgname=hel-blocks
pkgver=2.0.0
pkgrel=1
pkgdesc="A falling-blocks game with a Helwan Linux theme."
arch=('any')
url="https://github.com/helwan-linux/Helwan-Blocks"
license=('MIT')
depends=('python' 'python-pygame')
optdepends=('python-arabic-reshaper: Arabic UI language'
            'python-bidi: Arabic UI language'
            'ttf-dejavu: fonts with Arabic glyphs')
source=()
sha256sums=()

package() {
  install -d "$pkgdir/usr/share/$pkgname"
  cp -r "$startdir/hel-block-game/"* "$pkgdir/usr/share/$pkgname/"
  find "$pkgdir" -name __pycache__ -prune -exec rm -rf {} +
  chmod +x "$pkgdir/usr/share/$pkgname/main.py"

  install -d "$pkgdir/usr/bin"
  printf '#!/bin/sh\nexec python3 /usr/share/%s/main.py "$@"\n' "$pkgname" > "$pkgdir/usr/bin/hel-blocks"
  chmod 755 "$pkgdir/usr/bin/hel-blocks"

  install -Dm644 "$startdir/hel-block-game/helwan-blocks.desktop" \
    "$pkgdir/usr/share/applications/helwan-blocks.desktop"
}
