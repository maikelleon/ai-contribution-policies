# Empirical Standards checklist

Article: AI-Contribution Policies in Open Source: Accepted Work and the Contributor Base After Adoption. Author: Maikel Leon, Department of Business Technology, University of Miami Business School, Coral Gables, Florida, United States (mleon@miami.edu).

This checklist maps each essential attribute of the general standard and of the repository-mining standard of the Empirical Standards for Software Engineering Research (Ralph et al. 2021, arXiv:2010.03525), and of the supplements that those attributes invoke, to the place where the article addresses it. The attribute texts are quoted, in a few rows condensed, from the standards' repository (github.com/acmsigsoft/EmpiricalStandards, version of November 26, 2026, commit a207141), which is released under CC0. Section, table, figure, and appendix numbers refer to the article; folder names refer to this repository. Status is Met, In part (with a note), or Not applicable.

# General standard: essential attributes

| Attribute | Status | Where in the article |
|:------------------------------------------|:-------|:----------------------------------|
| states a purpose, problem, objective, or research question | Met | Sect. 1 (research questions RQ1 to RQ4) |
| explains why the purpose, problem, etc. is important (motivation) | Met | Sect. 1; Sect. 2.1 |
| defines jargon, acronyms and key concepts | Met | Table 2 (constructs); terms and acronyms defined at first use |
| names the methodology or methodologies used | Met | Sect. 4 (repository mining; staggered difference-in-differences) |
| methodology is appropriate (not necessarily optimal) for stated purpose, problem, etc. | Met | Sect. 4.1; Sect. 1 (scope of the questions) |
| describes in detail what, where, when and how data were collected | Met | Sect. 4.1, 4.2, and 4.4; Appendix B; `sources/` |
| describes in detail how the data were analyzed | Met | Sect. 4.6 to 4.8; Appendix F; `analysis/` |
| presents results | Met | Sect. 5; Tables 4 to 10; Figs. 3 and 4; Appendix E |
| results directly address research questions | Met | Sect. 5 (its opening paragraph maps each subsection to its research question) |
| enumerates and validates assumptions of statistical tests used (if any) | Met | Sect. 4.7 (four assumptions; pre-adoption path, joint test, bounds, placebo runs); Sect. 4.8 (anticipation); Sect. 6.3 (spillover); Appendices E and F |
| discusses implications of the results | Met | Sect. 6.2 |
| discloses all major limitations | Met | Sect. 3.3; Sect. 6.3 |
| states clear conclusions which are linked to research question (or purpose, etc.) and supported by explicit evidence (data/observations) or arguments | Met | Sect. 6.1; Sect. 7 |
| contributes in some way to the collective body of knowledge | Met | Sect. 1 (contributions); the registry and codes in this repository |
| language is not misleading; any grammatical problems do not substantially hinder understanding | Met | Sect. 4.7 fixes the three terms used for results; Sect. 4.8 restricts the word effect |
| acknowledges and mitigates potential risks, harms, burdens or unintended consequences of the research | Met | Sect. 4.1 (last paragraph); Statements and Declarations; ethics table below |
| visualizations/graphs are not misleading | Met | Figs. 1 to 4 (counts from zero; estimates with their intervals and a zero line) |
| complies with all applicable empirical standards | Met | This checklist (general and repository-mining standards, with the supplements below) |

# Repository-mining standard: essential attributes

| Attribute | Status | Where in the article |
|:------------------------------------------|:-------|:----------------------------------|
| explains why repository mining is appropriate for the proposed research problem | Met | Sect. 4.1 (second paragraph); Sect. 1 (projects without pull requests) |
| defines unit(s) of analysis or observation | Met | Sect. 4.1 (repository-month); Sect. 4.2 (artifact); Sect. 4.6 (incumbent, for exit) |
| describes and justifies the data sources | Met | Sect. 4.1; Sect. 4.2; `sources/` |
| describes and justifies how the repositories are selected from the data sources | Met | Sect. 4.2; Sect. 4.5; Fig. 2; Appendix D |
| describes how the inclusion and exclusion criteria were validated | Met | Sect. 4.2 (every match of the scan read; comparison with the dataset of Hora et al.; final scan); Appendix B |
| describes the selected repositories | Met | Appendix A (Table A1); Table 6; Appendix D (Table D1); `registry/repositories.csv` |
| describes the procedure for the acquisition | Met | Sect. 4.1 (clones without file contents in November 2026; every commit reachable from the head of the default branch) |
| if the data obtained is too large to be processed in its entirety, explains why and the sampling strategy | Not applicable | Every repository of the registry and of the comparison pool that passes the activity rule is analyzed in full (Sect. 4.5); Appendix D describes the pool |
| describes dataset characteristics including size of the selected repositories, and dataset attributes relevant to the study at hand | Met | Table 6; Fig. 2; Sect. 4.5; Appendix D |
| describes data preprocessing steps | Met | Sect. 4.4 (merges, automation accounts, identities, months, transformations); Appendix B |
| manual annotations: uses multiple annotators; reports the number of annotators | Met | Sect. 4.3 (two independent codings of the dimensions that define the families) |
| manual annotations: describes the annotators | In part | Sect. 4.3: the first coding was carried out with Claude under the author's direction; the second coder, a paid research assistant, coded without access to the first codes, the outcomes, or other studies' codes. Demographics and experience are not reported. |
| manual annotations: describes in detail the annotation procedure | Met | Sect. 4.3; Appendix C; `coding/` (codebook) |
| manual annotations: assesses inter-rater reliability | Met | Sect. 4.3; Table C1 |
| describes and justifies measures or metrics used | Met | Table 2; Sect. 4.4 |
| uses previously validated measures, quantitatively assesses construct validity, or both | Met | Sect. 4.4 (established measures of accepted commits, core and peripheral contributors, and disengagement); Sect. 6.3 (construct validity); Appendix E (alternative transformations) |
| if predictive modeling is used, complies with the Data Science Standard | Not applicable | No predictive modeling |
| discusses threats to external validity | Met | Sect. 6.3 |

# Supplements invoked by the essential attributes

## Sampling

| Attribute | Status | Where in the article |
|:------------------------------------------|:-------|:----------------------------------|
| explains the goal of sampling | Met | Sect. 4.5 and Appendix D: every adopter of the registry that passes the activity rule, and a comparison pool of large and widely used projects like the adopters |
| explains the sampling strategy, in particular the different filtering steps involved or the reasons for selecting certain objects | Met | Sect. 4.2; Sect. 4.5; Fig. 2; Appendix D |
| explains why the sampling strategy is reasonable (not necessarily optimal) for the sampling goal | Met | Appendix D; Sect. 4.5 (one activity rule for both groups) |
| explains the reasoning behind the selection of study objects | Met | Sect. 4.2; Appendix D |
| reports the sample size | Met | Fig. 2; Sect. 4.5; the number of adopters behind every estimate |
| attributes that are essential only if representativeness is a goal | Not applicable | Representativeness is not a goal; Sect. 6.3 states that the estimates do not transfer to small projects |

## Inter-rater reliability and agreement

| Attribute | Status | Where in the article |
|:------------------------------------------|:-------|:----------------------------------|
| clearly states what properties were rated | Met | Sect. 4.3; Table C1 (relevance, stance, disclosure, and the family they imply) |
| clearly states how many raters rated each property | Met | Sect. 4.3 (two codings of the three dimensions that define the families; one coding of the other dimensions) |
| describes the process by which two or more raters independently rated properties of research objects, or justifies a single rater | Met for the family dimensions | Sect. 4.3 (independent second coding without access to the first codes). The descriptive dimensions rest on one coding, which Sect. 4.3 states; they define no treatment, and human accountability is also compared with the codes of Hora et al. |
| describes how disagreements were resolved | Met | Sect. 4.3 (settled by the author from the texts before any estimate); `coding/` (adjudication log) |
| indicates the variable type (nominal, ordinal, interval, ratio) of the ratings | Met | Sect. 4.3 (nominal) |
| reports an appropriate statistical measure of IRR/IRA | Met | Sect. 4.3 and Table C1 (percent agreement; Krippendorff's alpha for nominal data); Sect. 4.3 (kappa against the codes of Hora et al.) |

## Ethics (secondary data)

| Attribute | Status | Where in the article |
|:------------------------------------------|:-------|:----------------------------------|
| describes all plausible, non-trivial potential risks or harms to data custodians and data subjects | Met | Sect. 4.1 (commit metadata identify people; the risk of singling out individuals). The projects are named because their rules are public statements. |
| describes any steps taken to mitigate risks or harms | Met | Sect. 4.1 (identities used only to count; no individual's activity reported; no contributor contacted; salted hashes with the salt withheld) |
| justifies the taking of risks and/or the causing of harm in terms of the claimed benefits of the research | In part | Sect. 4.1 states that the released data show nothing about any person beyond the public histories; the benefits are the contributions listed in Sect. 1 |
| states the grounds on which the data used was legitimately available to the researchers | Met | Sect. 4.1 (histories that each project distributes in full to every clone; public policy texts); README (texts quoted under the projects' licenses) |
| explains how the research falls within the permissions given by the original data subjects | In part | Contributors publish their author metadata in the public history of each project (Sect. 4.1), and the study uses it only to count. Platform terms are not discussed. |
| explains the provenance of the original data | Met | Sect. 4.1 (the project's own working record, replicated by git to every clone, not an export curated by a platform) |
| explains how participants' privacy and reputation was respected in the conduct and reporting of the research, including combined datasets | Met | Sect. 4.1; the histories are combined with the registry at the level of repositories, and the comparison with Hora et al. concerns policies, not persons |
| explains how the privacy and consent of data subjects was respected, and how any further publication of the data will respect their expectations | In part | The released author-level series carry salted hashes with the salt withheld (Sect. 4.1; Statements and Declarations). Data-protection legislation is not discussed. |

# Repository-mining standard: desirable and extraordinary attributes

Desirable attributes that the article meets: supplemental materials (this repository); future work that uses the same sample (Sect. 6.2); triangulation (the comparison with the codes of Hora et al., Sect. 4.3); formal hypotheses (Sect. 3.2); theory (Sect. 2.4 and Sect. 3); ethical issues in mining software repositories (Sect. 4.1); analysis of cases in which the usual extraction fails, namely dating by the introducing commit and by the creation of an agent-instruction file (Sect. 4.2, Appendix B); and a test of the whole procedure on placebo data (Sect. 4.7, Appendix F). Desirable attributes that it does not meet: probability sampling (the comparison pool is drawn from public rankings, Appendix D), the annotators' reflection on their own biases, and a quantitative assessment of construct validity such as factor analysis. The extraordinary attribute, establishing causality through longitudinal analysis, is approached with a longitudinal quasi-experimental design, and the article words its conclusions as changes relative to comparison projects under the assumptions stated in Sect. 4.7 and 4.8.
