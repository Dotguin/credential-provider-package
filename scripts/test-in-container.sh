#!/usr/bin/env bash
set -euo pipefail
shopt -s dotglob nullglob

format=$1 machine=$2 version=$3 upgraded=$4 hash=$5
name=ecr-credential-provider
base=/opt/credential-provider
binary=$base/bin/$name
docs=$base/docs/$name
config=$base/config/credential-provider.yaml
other=$base/bin/another-provider
other_doc=$base/docs/another-provider/README.md
[[ $(uname -m) == "$machine" ]]
install -d -m 0755 "$base/config" "$base/bin" "$base/docs/another-provider" /results
printf 'operator-managed YAML\n' > "$config"
printf 'another executable\n' > "$other"
printf 'other provider documentation\n' > "$other_doc"
chmod 0640 "$config"
chmod 0750 "$other"
chmod 0644 "$other_doc"
sha256sum "$config" "$other" "$other_doc" > /test/user-files

modes() {
    [[ $(stat -c '%a:%u:%g' "$1") == "$2" && ! -L $1 ]]
}
preserved() {
    sha256sum -c /test/user-files
    modes "$config" 640:0:0
    modes "$other" 750:0:0
    modes "$other_doc" 644:0:0
}
installed() {
    local expected=$1 file
    local -a installed_docs=("$docs"/*)
    case $format in
        deb) [[ $(dpkg-query -W -f='${Version}' "$name") == "$expected" ]] ;;
        rpm) [[ $(rpm -q --qf '%{VERSION}-%{RELEASE}' "$name") == "$expected" ]] ;;
    esac
    printf '%s  %s\n' "$hash" "$binary" | sha256sum -c -
    modes "$binary" 755:0:0
    for file in "$base" "$base/bin" "$base/docs" "$base/config" "$docs"; do
        [[ -d $file ]]
        modes "$file" 755:0:0
    done
    for file in LICENSE NOTICE THIRD-PARTY-LICENSES BUNDLED-LICENSES README.md credential-provider.yaml.example; do
        [[ -s $docs/$file ]]
        modes "$docs/$file" 644:0:0
    done
    [[ ${#installed_docs[@]} == 6 ]]
    preserved
}
removed() {
    [[ ! -e $binary && ! -e $docs ]]
    preserved
}

case $format in
    deb)
        dpkg -i "/packages/current.deb"
        installed "$version"
        bash smoke.sh "$binary" "v${version%-*}"
        dpkg -i "/packages/current.deb"
        installed "$version"
        dpkg -i "/packages/upgrade.deb"
        installed "$upgraded"
        dpkg --force-downgrade -i "/packages/current.deb"
        installed "$version"
        dpkg -r "$name"
        removed
        dpkg --purge "$name"
        removed
        ;;
    rpm)
        rpm -U "/packages/current.rpm"
        installed "$version"
        bash smoke.sh "$binary" "v${version%-*}"
        rpm -U --replacepkgs "/packages/current.rpm"
        installed "$version"
        rpm -U "/packages/upgrade.rpm"
        installed "$upgraded"
        rpm -U --oldpackage "/packages/current.rpm"
        installed "$version"
        rpm -e "$name"
        removed
        ;;
esac
uname -r > /results/kernel
cat /etc/os-release > /results/os-release
