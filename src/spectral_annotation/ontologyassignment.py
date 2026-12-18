from dataclasses import dataclass
import os
from .mspepsearch import NistSpectralLibrary
import pandas as pd
import numpy as np 
import IsoSpecPy as iso
from sklearn.metrics.pairwise import cosine_similarity
class OntologyAssignment:
    """Assigns a confidence "Ontology Level" (PD_A/PD_B/PD_C/PD_D) to each MSPepSearch hit
    based on mass accuracy, fragmentation score, and which library it matched."""

    ISOTOPIC_SIMILARITY_THRESHOLD = 0.90

    def __init__(self, matching_results: pd.DataFrame,
                 metadata:pd.DataFrame):
        self.results = matching_results.copy()
        self.metadata = metadata.copy()
        # MSPepSearch's Delta(m/z) is Match(Hit) - Query(Search), so ppm error is
        # normalized against the theoretical/reference mass (Match Precursor m/z).
        self.results['Delta(ppm)'] = self._convert_to_ppm(
            self.results['Delta(m/z)'], self.results['Match Precursor m/z']
            )
        isotopic_distribution = self.metadata.set_index("Compound")["Isotope Distribution"].to_dict()
        self.results["Query Isotopic Distribution"] = (self.results["Query Signal"].str.strip()
                                                 .map(isotopic_distribution).fillna(pd.NA))

    @staticmethod
    def _convert_to_ppm(delta_mz, precursor_mz):
        return (delta_mz / precursor_mz) * 10**6
    @staticmethod
    def _theoretical_nominal_distribution(formula, prob_to_cover=0.9999, max_isotopes=None):
        sp = iso.IsoTotalProb(formula=formula, prob_to_cover=prob_to_cover)
        masses = np.array(list(sp.masses))
        probs = np.array(list(sp.probs))

        monoisotopic_mass = masses.min()
        # nominal isotope index = rounded mass defect from monoisotopic peak
        nominal_idx = np.round(masses - monoisotopic_mass).astype(int)

        n_bins = nominal_idx.max() + 1
        binned = np.zeros(n_bins)
        for idx, p in zip(nominal_idx, probs):
            binned[idx] += p

        if max_isotopes is not None:
            binned = binned[:max_isotopes]

        # rescale so M+0 = 100, matching Progenesis convention
        binned = binned / binned[0] * 100
        return binned
    
    @staticmethod
    def _convert_to_isotopic_distribution(row):
        return [float(x) for x in row.split(" - ")]
    @staticmethod
    def _cosine_similarity_nominal(theoretical, observed):
        theoretical = np.asarray(theoretical, dtype=float)
        observed = np.asarray(observed, dtype=float)

        n = max(len(theoretical), len(observed))
        t = np.zeros(n); t[:len(theoretical)] = theoretical
        o = np.zeros(n); o[:len(observed)] = observed

        sim = cosine_similarity(t.reshape(1, -1), o.reshape(1, -1))
        return float(sim[0, 0])

    def _isotopic_similarity(self):
        theoretical_cache = {}
        similarities = []
        for formula, observed in zip(self.results['Formula'], self.results['Query Isotopic Distribution']):
            if pd.isna(formula) or not formula or pd.isna(observed):
                similarities.append(np.nan)
                continue
            if formula not in theoretical_cache:
                theoretical_cache[formula] = self._theoretical_nominal_distribution(formula)
            observed_dist = self._convert_to_isotopic_distribution(observed)
            similarities.append(
                self._cosine_similarity_nominal(theoretical_cache[formula], observed_dist)
            )
        return pd.Series(similarities, index=self.results.index)

    def assign(self, public_database=True):
        if not public_database:
            return None

        nist_libs = {os.path.basename(lib.path) for lib in (
            NistSpectralLibrary.NIST26_HRMSMS_1,
            NistSpectralLibrary.NIST26_HRMSMS_2,
            NistSpectralLibrary.NIST26_HRMSMS_3,
            NistSpectralLibrary.NIST23_HRMSMS_1,
            NistSpectralLibrary.NIST23_HRMSMS_2,
        )}
        hmdb_libs = {os.path.basename(NistSpectralLibrary.HMDB_POS.path),
                     os.path.basename(NistSpectralLibrary.HMDB_NEG.path)}

        mass_ok = self.results['Delta(ppm)'].abs() <= 3
        high_frag_score = self.results['Fragmentation Score'] >= 300
        library_match = self.results['Library']

        # Still Testing Isotopic Similarity Function
        #self.results['Isotopic Similarity'] = self._isotopic_similarity()
        #isotope_ok = self.results['Isotopic Similarity'] >= self.ISOTOPIC_SIMILARITY_THRESHOLD

        pd_a = mass_ok & high_frag_score & library_match.isin(nist_libs)
        pd_b = mass_ok & high_frag_score & library_match.isin(hmdb_libs)
        #pd_c = ~mass_ok & high_frag_score & isotope_ok
        pd_d = mass_ok & ~high_frag_score
        nm = ~mass_ok & ~high_frag_score

        # mass_ok uses absolute ppm error so large negative deltas aren't misclassified as "on target".
        # np.select checks conditions in order, so pd_a/pd_b take priority over
        # pd_d at the frag_score == 300 boundary, matching the original if/elif chain.
        self.results['Ontology Level'] = np.select(
            [pd_a, pd_b, pd_d, nm],
            ['PD_A', 'PD_B', 'PD_D', "NM"],
            default=None
        )
        return None

