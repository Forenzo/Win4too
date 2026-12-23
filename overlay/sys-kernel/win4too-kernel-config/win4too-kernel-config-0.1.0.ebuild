# Copyright 2026 Win4too Contributors
# Distributed under the terms of the GNU General Public License v3

EAPI=8

DESCRIPTION="Win4too kernel configuration fragments and hardware defaults for GPD Win 4 (7640U)"
HOMEPAGE="https://github.com/Forenzo/Win4too"

LICENSE="GPL-3"
SLOT="0"
KEYWORDS="~amd64"
IUSE="+cachyos recovery"

S="${WORKDIR}"

src_install() {
	insinto /etc/kernel/config.d
	if use cachyos; then
		newins "${FILESDIR}/win4-7640u-cachyos.config" 90-win4too-7640u.config
	fi
	if use recovery; then
		newins "${FILESDIR}/win4-recovery.config" 80-win4too-recovery.config
	fi
}

pkg_postinst() {
	elog "Installed Win4too kernel config fragments into /etc/kernel/config.d/."
	elog "Gentoo distribution kernels (sys-kernel/cachyos-kernel and sys-kernel/gentoo-kernel)"
	elog "automatically merge these fragments on emerge."
}
