# Third-Party Notices

The search corpus and the files in `models/snippets_metadata.pkl` contain extracted code excerpts and source paths from the repositories below. The application provides links from search results to the exact upstream file revision used to build the corpus.

## Requests

- Repository: [psf/requests](https://github.com/psf/requests)
- Snapshot: `611c6162cbc4ac2020a2f91c7cfa4f3abf9bbb60`
- Main license: Apache License 2.0; see [licenses/requests/LICENSE](licenses/requests/LICENSE) and [licenses/requests/NOTICE](licenses/requests/NOTICE).
- Additional license files found in the checked-out repository are preserved under `licenses/requests/`.

## Flask

- Repository: [pallets/flask](https://github.com/pallets/flask)
- Snapshot: `d086db856be187255b8ec61ef409357393020f32`
- Main license: BSD 3-Clause; see [licenses/flask/LICENSE.txt](licenses/flask/LICENSE.txt).
- Example-specific license files found in the checked-out repository are preserved under `licenses/flask/examples/`.

## scikit-learn

- Repository: [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn)
- Snapshot: `e316dbeeebfd8f38cf293d6443ce81aaa33686d3`
- Main license: BSD 3-Clause; see [licenses/scikit-learn/COPYING](licenses/scikit-learn/COPYING).
- License files for included vendored components and other discovered repository components are preserved under `licenses/scikit-learn/`.

## CodeBERT model

The application loads `microsoft/codebert-base` from [its Hugging Face model page](https://huggingface.co/microsoft/codebert-base). Model weights are downloaded when the service starts; they are not stored in this repository. The model card has no license metadata. The [CodeBERT source repository license](https://github.com/microsoft/CodeBERT/blob/master/LICENSE) is for source code; it should not be assumed to cover the pretrained weights. See the upstream [weights-license clarification issue](https://github.com/microsoft/CodeBERT/issues/338). Review the weight terms before public redistribution or commercial use.

## Project code

No separate license has been chosen for the original Semantic Code Search application code yet. The upstream licenses above apply to their respective excerpts and components, not automatically to the original application code.



