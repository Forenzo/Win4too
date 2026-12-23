# Copyright 2026 Win4too Contributors
# Distributed under the terms of the GNU General Public License v3

EAPI=8

DISTUTILS_USE_PEP517=setuptools
PYTHON_COMPAT=( python3_{11..13} )

inherit distutils-r1 git-r3 systemd

DESCRIPTION="Standalone handheld power management daemon and CLI for Win4too (GPD Win 4)"
HOMEPAGE="https://github.com/Forenzo/Win4too"
EGIT_REPO_URI="https://github.com/Forenzo/Win4too.git"
EGIT_BRANCH="develop/foundation"

LICENSE="GPL-3"
SLOT="0"
IUSE="systemd"

S="${WORKDIR}/${P}/power"

src_install() {
	distutils-r1_src_install

	insinto /etc/win4too
	doins config/profiles.json config/win4too-powerd.conf

	newinitd openrc/win4too-powerd win4too-powerd
	if use systemd; then
		systemd_dounit systemd/win4too-powerd.service
	fi
}
