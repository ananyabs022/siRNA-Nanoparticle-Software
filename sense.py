import pandas as pd
import math
import xgboost as xgb

def binary_encode_sirna(sequence, max_len):
    """
    Converts an siRNA sequence into binary encoded features with padding.

    Args:
        sequence: A string representing the siRNA sequence or None/NaN.
        max_len: The maximum sequence length to pad to.

    Returns:
        A dictionary of binary encoded features, or an empty dictionary
        if the sequence is None or NaN.
    """
    encoded_sequence = {}
    nucleotides = ['A', 'U', 'C', 'G']

    if pd.isna(sequence):
        sequence = ''

    padded_sequence = sequence.ljust(max_len, 'N')

    for i in range(max_len):
        nucleotide = padded_sequence[i]
        for nuc in nucleotides:
            encoded_sequence[f'nucleotide_{i}_{nuc}'] = 1 if nucleotide == nuc else 0
        encoded_sequence[f'nucleotide_{i}_N'] = 1 if nucleotide == 'N' else 0

    return encoded_sequence

def calculate_gc_content(sequence):
    """
    Calculates the GC content of an siRNA sequence.

    Args:
        sequence: A string representing the siRNA sequence or None/NaN.

    Returns:
        The GC content (float) or 0.0 if the sequence is None or NaN or empty.
    """
    if pd.isna(sequence) or not sequence:
        return 0.0
    gc_count = sequence.count('G') + sequence.count('C')
    return gc_count / len(sequence)

def calculate_au_content(sequence):
    """
    Calculates the AU content of an siRNA sequence.

    Args:
        sequence: A string representing the siRNA sequence or None/NaN.

    Returns:
        The AU content (float) or 0.0 if the sequence is None or NaN or empty.
    """
    if pd.isna(sequence) or not sequence:
        return 0.0
    au_count = sequence.count('A') + sequence.count('U')
    return au_count / len(sequence)

def calculate_dinucleotide_counts(sequence):
    """
    Calculates the counts of all possible di-nucleotides in an siRNA sequence.

    Args:
        sequence: A string representing the siRNA sequence or None/NaN.

    Returns:
        A dictionary of di-nucleotide counts, or an empty dictionary
        if the sequence is None or NaN or too short.
    """
    dinucleotides = ['AA', 'AU', 'AC', 'AG', 'UA', 'UU', 'UC', 'UG',
                     'CA', 'CU', 'CC', 'CG', 'GA', 'GU', 'GC', 'GG']
    counts = {di: 0 for di in dinucleotides}

    if pd.isna(sequence) or len(sequence) < 2:
        return counts

    for i in range(len(sequence) - 1):
        dinucleotide = sequence[i:i+2]
        if dinucleotide in counts:
            counts[dinucleotide] += 1
    return counts

def calculate_sequence_entropy(sequence):
    """
    Calculates the sequence entropy of an siRNA sequence.

    Args:
        sequence: A string representing the siRNA sequence or None/NaN.

    Returns:
        The sequence entropy (float) or 0.0 if the sequence is None or NaN or empty.
    """
    if pd.isna(sequence) or not sequence:
        return 0.0

    nucleotide_counts = {}
    for nucleotide in sequence:
        nucleotide_counts[nucleotide] = nucleotide_counts.get(nucleotide, 0) + 1

    entropy = 0.0
    total_length = len(sequence)
    for count in nucleotide_counts.values():
        probability = count / total_length
        if probability > 0: # Avoid log2(0)
             entropy -= probability * math.log2(probability)

    return entropy

def preprocess_sequences_for_prediction(sequences_list, nanoparticle_type, max_sequence_length, training_columns):
    """
    Preprocesses a list of siRNA sequences and nanoparticle type for prediction.

    Args:
        sequences_list: A list of strings representing the siRNA sequences.
        nanoparticle_type: A string representing the nanoparticle type ('Lipid' or 'Chitosan').
        max_sequence_length: The maximum sequence length from the training data.
        training_columns: List of column names from the training data features.

    Returns:
        A pandas DataFrame with processed features, aligned to training data columns.
    """
    encoded_sequences = [binary_encode_sirna(seq, int(max_sequence_length)) for seq in sequences_list]
    encoded_sequences_df = pd.DataFrame(list(encoded_sequences))

    gc_content_list = [calculate_gc_content(seq) for seq in sequences_list]
    au_content_list = [calculate_au_content(seq) for seq in sequences_list]
    dinucleotide_features_list = [calculate_dinucleotide_counts(seq) for seq in sequences_list]
    sequence_entropy_list = [calculate_sequence_entropy(seq) for seq in sequences_list]

    sequence_derived_df = pd.DataFrame({
        'GC_Content': gc_content_list,
        'AU_Content': au_content_list,
        'Sequence_Entropy': sequence_entropy_list
    })

    dinucleotide_df = pd.DataFrame(dinucleotide_features_list)

    nanoparticle_encoded_df = pd.get_dummies([nanoparticle_type] * len(sequences_list), prefix='nanoparticle')

    for col in ['nanoparticle_Chitosan', 'nanoparticle_Lipid']:
        if col not in nanoparticle_encoded_df.columns:
            nanoparticle_encoded_df[col] = 0

    combined_features = pd.concat([encoded_sequences_df, sequence_derived_df, dinucleotide_df, nanoparticle_encoded_df], axis=1)

    for col in training_columns:
        if col not in combined_features.columns:
            combined_features[col] = 0

    combined_features = combined_features[training_columns]

    combined_features_filled = combined_features.fillna(0)

    return combined_features_filled

def run_prediction_model(sequences, nanoparticle_type_for_prediction):

    loaded_model = xgb.Booster()

    model_path = 'xgboost_model.json'
    loaded_model.load_model(model_path)

    max_sequence_length_loaded = 45.0
    training_columns_loaded = ['nucleotide_0_A', 'nucleotide_0_U', 'nucleotide_0_C', 'nucleotide_0_G', 'nucleotide_0_N', 'nucleotide_1_A', 'nucleotide_1_U', 'nucleotide_1_C', 'nucleotide_1_G', 'nucleotide_1_N', 'nucleotide_2_A', 'nucleotide_2_U', 'nucleotide_2_C', 'nucleotide_2_G', 'nucleotide_2_N', 'nucleotide_3_A', 'nucleotide_3_U', 'nucleotide_3_C', 'nucleotide_3_G', 'nucleotide_3_N', 'nucleotide_4_A', 'nucleotide_4_U', 'nucleotide_4_C', 'nucleotide_4_G', 'nucleotide_4_N', 'nucleotide_5_A', 'nucleotide_5_U', 'nucleotide_5_C', 'nucleotide_5_G', 'nucleotide_5_N', 'nucleotide_6_A', 'nucleotide_6_U', 'nucleotide_6_C', 'nucleotide_6_G', 'nucleotide_6_N', 'nucleotide_7_A', 'nucleotide_7_U', 'nucleotide_7_C', 'nucleotide_7_G', 'nucleotide_7_N', 'nucleotide_8_A', 'nucleotide_8_U', 'nucleotide_8_C', 'nucleotide_8_G', 'nucleotide_8_N', 'nucleotide_9_A', 'nucleotide_9_U', 'nucleotide_9_C', 'nucleotide_9_G', 'nucleotide_9_N', 'nucleotide_10_A', 'nucleotide_10_U', 'nucleotide_10_C', 'nucleotide_10_G', 'nucleotide_10_N', 'nucleotide_11_A', 'nucleotide_11_U', 'nucleotide_11_C', 'nucleotide_11_G', 'nucleotide_11_N', 'nucleotide_12_A', 'nucleotide_12_U', 'nucleotide_12_C', 'nucleotide_12_G', 'nucleotide_12_N', 'nucleotide_13_A', 'nucleotide_13_U', 'nucleotide_13_C', 'nucleotide_13_G', 'nucleotide_13_N', 'nucleotide_14_A', 'nucleotide_14_U', 'nucleotide_14_C', 'nucleotide_14_G', 'nucleotide_14_N', 'nucleotide_15_A', 'nucleotide_15_U', 'nucleotide_15_C', 'nucleotide_15_G', 'nucleotide_15_N', 'nucleotide_16_A', 'nucleotide_16_U', 'nucleotide_16_C', 'nucleotide_16_G', 'nucleotide_16_N', 'nucleotide_17_A', 'nucleotide_17_U', 'nucleotide_17_C', 'nucleotide_17_G', 'nucleotide_17_N', 'nucleotide_18_A', 'nucleotide_18_U', 'nucleotide_18_C', 'nucleotide_18_G', 'nucleotide_18_N', 'nucleotide_19_A', 'nucleotide_19_U', 'nucleotide_19_C', 'nucleotide_19_G', 'nucleotide_19_N', 'nucleotide_20_A', 'nucleotide_20_U', 'nucleotide_20_C', 'nucleotide_20_G', 'nucleotide_20_N', 'nucleotide_21_A', 'nucleotide_21_U', 'nucleotide_21_C', 'nucleotide_21_G', 'nucleotide_21_N', 'nucleotide_22_A', 'nucleotide_22_U', 'nucleotide_22_C', 'nucleotide_22_G', 'nucleotide_22_N', 'nucleotide_23_A', 'nucleotide_23_U', 'nucleotide_23_C', 'nucleotide_23_G', 'nucleotide_23_N', 'nucleotide_24_A', 'nucleotide_24_U', 'nucleotide_24_C', 'nucleotide_24_G', 'nucleotide_24_N', 'nucleotide_25_A', 'nucleotide_25_U', 'nucleotide_25_C', 'nucleotide_25_G', 'nucleotide_25_N', 'nucleotide_26_A', 'nucleotide_26_U', 'nucleotide_26_C', 'nucleotide_26_G', 'nucleotide_26_N', 'nucleotide_27_A', 'nucleotide_27_U', 'nucleotide_27_C', 'nucleotide_27_G', 'nucleotide_27_N', 'nucleotide_28_A', 'nucleotide_28_U', 'nucleotide_28_C', 'nucleotide_28_G', 'nucleotide_28_N', 'nucleotide_29_A', 'nucleotide_29_U', 'nucleotide_29_C', 'nucleotide_29_G', 'nucleotide_29_N', 'nucleotide_30_A', 'nucleotide_30_U', 'nucleotide_30_C', 'nucleotide_30_G', 'nucleotide_30_N', 'nucleotide_31_A', 'nucleotide_31_U', 'nucleotide_31_C', 'nucleotide_31_G', 'nucleotide_31_N', 'nucleotide_32_A', 'nucleotide_32_U', 'nucleotide_32_C', 'nucleotide_32_G', 'nucleotide_32_N', 'nucleotide_33_A', 'nucleotide_33_U', 'nucleotide_33_C', 'nucleotide_33_G', 'nucleotide_33_N', 'nucleotide_34_A', 'nucleotide_34_U', 'nucleotide_34_C', 'nucleotide_34_G', 'nucleotide_34_N', 'nucleotide_35_A', 'nucleotide_35_U', 'nucleotide_35_C', 'nucleotide_35_G', 'nucleotide_35_N', 'nucleotide_36_A', 'nucleotide_36_U', 'nucleotide_36_C', 'nucleotide_36_G', 'nucleotide_36_N', 'nucleotide_37_A', 'nucleotide_37_U', 'nucleotide_37_C', 'nucleotide_37_G', 'nucleotide_37_N', 'nucleotide_38_A', 'nucleotide_38_U', 'nucleotide_38_C', 'nucleotide_38_G', 'nucleotide_38_N', 'nucleotide_39_A', 'nucleotide_39_U', 'nucleotide_39_C', 'nucleotide_39_G', 'nucleotide_39_N', 'nucleotide_40_A', 'nucleotide_40_U', 'nucleotide_40_C', 'nucleotide_40_G', 'nucleotide_40_N', 'nucleotide_41_A', 'nucleotide_41_U', 'nucleotide_41_C', 'nucleotide_41_G', 'nucleotide_41_N', 'nucleotide_42_A', 'nucleotide_42_U', 'nucleotide_42_C', 'nucleotide_42_G', 'nucleotide_42_N', 'nucleotide_43_A', 'nucleotide_43_U', 'nucleotide_43_C', 'nucleotide_43_G', 'nucleotide_43_N', 'nucleotide_44_A', 'nucleotide_44_U', 'nucleotide_44_C', 'nucleotide_44_G', 'nucleotide_44_N', 'GC_Content', 'AU_Content', 'Sequence_Entropy', 'AA', 'AU', 'AC', 'AG', 'UA', 'UU', 'UC', 'UG', 'CA', 'CU', 'CC', 'CG', 'GA', 'GU', 'GC', 'GG', 'nanoparticle_Chitosan', 'nanoparticle_Lipid'] # Replace with loaded value

    X_new = preprocess_sequences_for_prediction(sequences, nanoparticle_type_for_prediction, max_sequence_length_loaded, training_columns_loaded)
    X_new_dmatrix = xgb.DMatrix(X_new)

    predictions = loaded_model.predict(X_new_dmatrix)

    return predictions