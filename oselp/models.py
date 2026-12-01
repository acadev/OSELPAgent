"""Explicit text-model selection policy. Names are not cryptographic attestations."""
DEFAULT_MODEL = 'granite3.3:2b'
TEXT_MODELS = {
    'granite3.3:2b': {
        'developer': 'IBM Granite Team',
        'license': 'Apache-2.0',
        'source': 'https://huggingface.co/ibm-granite/granite-3.3-2b-instruct',
    },
    'smollm2:1.7b': {
        'developer': 'Hugging Face Smol Models Research',
        'license': 'Apache-2.0',
        'source': 'https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct',
    },
}
