# Local Word Counter — convenience targets. See README.md for details.
.PHONY: install uninstall widget test lint bench bench-quick clean help

help:
	@echo "make install    Install core + service + widget (./install.sh)"
	@echo "make uninstall  Remove core + service + widget (./uninstall.sh)"
	@echo "make widget     Install only the KDE/XFCE panel widget"
	@echo "make test       Run tests (no keyboard/desktop needed)"
	@echo "make lint       Compile/syntax checks"
	@echo "make bench      Run full benchmarks (see BENCHMARKS.md)"
	@echo "make bench-quick  Run small benchmark smoke test"
	@echo "make clean      Remove __pycache__ and temp files"

install:
	bash ./install.sh

uninstall:
	bash ./uninstall.sh

widget:
	bash ./scripts/install-widgets.sh

test:
	python3 -m unittest discover -s tests -v
	bash tests/test_wordcount.sh

lint:
	python3 -m py_compile src/local-wordcounter.py src/counter_core.py ports/wordcount.py windows/counter_win.py windows/tray.py macos/counter_mac.py macos/menubar.py benchmarks/bench.py tests/test_counter.py tests/test_edge_cases.py tests/test_integration.py tests/test_static.py tests/test_counter_core.py tests/test_keymaps.py
	bash -n src/wordcount install.sh uninstall.sh scripts/install-widgets.sh tests/test_wordcount.sh macos/install.sh macos/uninstall.sh
	python3 -m json.tool widgets/kde/org.chandan.localwordcounter/metadata.json > /dev/null
	@if command -v systemd-analyze >/dev/null 2>&1; then systemd-analyze verify systemd/local-wordcounter.service 2>/dev/null || true; fi
	@echo "lint OK"

bench:
	python3 benchmarks/bench.py

bench-quick:
	python3 benchmarks/bench.py --quick

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete
