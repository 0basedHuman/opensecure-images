from policies.normalize import package_key


def test_package_key():
    deb = "pkg:deb/ubuntu/libc6@1?arch=amd64&distro=ubuntu-26.04"
    key = package_key(deb, "trivy")
    assert key == package_key(deb + "&upstream=glibc", "grype")
    assert key != package_key(deb.replace("amd64", "arm64"), "grype")
    assert key != package_key(deb.replace("26.04", "24.04"), "grype")
    assert package_key(None, "trivy") != package_key(None, "grype")
