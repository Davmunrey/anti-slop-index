# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
class AntiSlop < Formula
  desc "Review code changes, score drafts and run a team console"
  homepage "https://github.com/Davmunrey/anti-slop-index"
  url "https://github.com/Davmunrey/anti-slop-index.git",
      revision: "bfe4e723b64befc7bfc77e5977738e766148bd22"
  version "0.15.0"
  license all_of: ["Apache-2.0", "CC-BY-4.0"]
  head "https://github.com/Davmunrey/anti-slop-index.git", branch: "main"

  depends_on "oxlint"
  depends_on "python@3.14"
  depends_on "ruff"

  def install
    prefix.install "LICENSE", "LICENSE-CODE", "NOTICE"
    (libexec/"anti_slop").install Dir["scorer/*.py"], "scorer/rules", "scorer/console",
                                  "scorer/coding.md", "scorer/website.md"

    python = Formula["python@3.14"].opt_bin/"python3.14"
    bin.mkpath
    {
      "slop-code"    => "anti_slop.web:code_main",
      "slop-console" => "anti_slop.console:main",
      "slop-score"   => "anti_slop.slop_score:main",
      "slop-web"     => "anti_slop.web:main",
    }.each do |name, entry|
      mod, function = entry.split(":")
      script = bin/name
      script.write <<~PYTHON
        #!#{python} -IBS
        import os
        import sys
        from pathlib import Path

        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libexec"))
        os.environ["PATH"] = os.pathsep.join([
            "#{Formula["ruff"].opt_bin}", "#{Formula["oxlint"].opt_bin}", os.environ.get("PATH", os.defpath)
        ])
        from #{mod} import #{function}
        sys.exit(#{function}())
      PYTHON
      script.chmod 0755
    end
  end

  test do
    assert_equal (libexec/"anti_slop/coding.md").read, shell_output("#{bin}/slop-code show")
    assert_equal (libexec/"anti_slop/website.md").read, shell_output("#{bin}/slop-web show")
    assert_match "chat-style", shell_output("#{bin}/slop-score --list-rules")
    assert_match "LOGIC001", shell_output("#{bin}/slop-code cases --id discount-example")
    assert_match "preview", shell_output("#{bin}/slop-code advisories --json")
    assert_match "--dependents", shell_output("#{bin}/slop-code graph --help")
    assert_match "--contracts", shell_output("#{bin}/slop-code generate-tests --help")
    assert_match "--project-imports", shell_output("#{bin}/slop-code generate-tests --help")
    assert_match "--apply", shell_output("#{bin}/slop-code repair --help")
    assert_match "serve", shell_output("#{bin}/slop-console --help")
    %w[index.html console.css console.js mark.svg].each do |asset|
      assert_path_exists libexec/"anti_slop/console"/asset
    end

    (testpath/"example.py").write "print(42)\n"
    (testpath/"example.ts").write "export const count = 42;\n"
    system bin/"slop-code", "verify", "example.py", "example.ts"
  end
end
