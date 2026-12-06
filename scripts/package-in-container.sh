#!/usr/bin/env bash
set -euo pipefail

format=$1 version=$2 revision=$3 arch=$4
name=ecr-credential-provider
root=/work/payload
base=$root/opt/credential-provider
export SOURCE_DATE_EPOCH
install -d -m 0755 "$base/bin" "$base/config" "$base/docs/$name" /artifacts
install -m 0755 "/input/$name" "$base/bin/"
install -m 0644 /input/upstream-licenses/* /packaging/docs/README.md \
    /packaging/config/credential-provider.yaml.example "$base/docs/$name/"
find "$root" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +

render() {
    sed -e "s/@VERSION@/$version/g" -e "s/@REVISION@/$revision/g" \
        -e "s/@ARCH@/$arch/g" -e "s/@MAINTAINER@/$PACKAGE_MAINTAINER/g" "$1"
}
case $format in
    deb)
        package=/artifacts/${name}_${version}-${revision}_${arch}.deb
        install -d -m 0755 "$root/DEBIAN"
        render /packaging/deb/control.in > "$root/DEBIAN/control"
        dpkg-deb --root-owner-group -Zxz --uniform-compression --build "$root" "$package"
        [[ $(dpkg-deb -f "$package" Version) == "$version-$revision" ]]
        [[ $(dpkg-deb -f "$package" Architecture) == "$arch" ]]
        [[ $(dpkg-deb -f "$package" Depends) == ca-certificates ]]
        [[ $(dpkg-deb --ctrl-tarfile "$package" | tar -tf -) == $'./\n./control' ]]
        dpkg-deb -x "$package" /work/unpacked
        dpkg-deb --version > /artifacts/tool-version.txt
        ;;
    rpm)
        package=/artifacts/$name-$version-$revision.$arch.rpm
        render "/packaging/rpm/$name.spec.in" > /work/provider.spec
        rpmbuild -bb --target "$arch" --define '_topdir /work/rpmbuild' /work/provider.spec
        mv -- "/work/rpmbuild/RPMS/$arch/${package##*/}" "$package"
        query=$(rpm -qp --qf '%{NAME} %{VERSION} %{RELEASE} %{ARCH} %{PAYLOADCOMPRESSOR}' "$package")
        [[ $query == "$name $version $revision $arch xz" ]]
        rpm -qp --requires "$package" | grep -Fx ca-certificates
        [[ -z $(rpm -qp --scripts --triggers "$package") ]]
        if rpm -qpl "$package" | grep -x /opt; then
            echo "RPM must not own /opt" >&2
            exit 1
        fi
        mkdir /work/unpacked
        (cd /work/unpacked && rpm2cpio "$package" | cpio -idm --quiet)
        rpmbuild --version > /artifacts/tool-version.txt
        ;;
esac
[[ $(ls -A /work/unpacked) == opt ]]
diff -r "$root/opt" /work/unpacked/opt
