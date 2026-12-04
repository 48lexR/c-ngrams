##
# Final Project: LING 401
#
# @file
# @version 0.1

PDF = bullard-ling-401-final-project.pdf

$(PDF): src.ms
	groff -Tpdf -ms $< > $@

.PHONY: clean
clean:
	rm -f $(PDF)

# end
