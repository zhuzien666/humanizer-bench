# Selected figure refinements

Fig1 A and old Fig2 C, refined without replacing old manuscript assets.

- fig1/fig.png, fig.pdf, fig.embedded.svg
- old_fig2/fig.png, fig.pdf, fig.embedded.svg
- selected_figures_with_captions.pdf: two standalone vector figure pages with captions.
- captions.md: English captions containing the qualifications removed from inside the figures.
- STYLE_GUIDE.md and palette.json: shared semantic color/marker and axis rules for subsequent regenerated figures.

Use the shared figure Python environment to run refine_selected.py. Fig1 rendering, font embedding and PDF export use the installed FigGenie tools, with meta.font=arial (Arimo). Verification and unchanged-file records are in results/figure_redesign/20261123_selected_v1/.
