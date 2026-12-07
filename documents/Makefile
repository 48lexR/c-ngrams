##
# Final Project: LING 401
#
# @file
# @version 0.1

PDF = bullard-ling-401-final-project.pdf
PYTHON ?= $(abspath ../.venv/bin/python)
RESULTS = ../results-c.csv ../results-char.csv
FIGURES = $(foreach m,nll ppl,$(foreach s,laplace addk backoff,figures/$(m)-$(s).pdf)) figures/unseen.pdf

# -U (unsafe mode) lets .PDFPIC read the figure files
$(PDF): src.ms $(FIGURES)
	groff -Tpdf -U -ms $< > $@

$(FIGURES) &: make_figures.py $(RESULTS)
	$(PYTHON) make_figures.py $(RESULTS) figures

.PHONY: clean
clean:
	rm -f $(PDF) $(FIGURES)

# end
