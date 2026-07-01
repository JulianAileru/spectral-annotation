library(mspepsearchr)
library(mssearchr)

setwd("C:/Users/jaileru/Projects/spectral-annotation")

poslib1 = "spectral_libraries/NIST/hr_msms_nist/"
poslib2 = "spectral_libraries/NIST/hr_msms_nist#2/"
neglib = "spectral_libraries/HMDB/HMDB_NEG_EXP_NIST_LIB/"
query = "testing/input/lamotrigine-2-nist.msp"
query = mssearchr::ReadMsp(query)
spectral_libraries = c(poslib1,poslib2)
IdMsMs <- IdentitySearchMsMs(query,libraries=spectral_libraries,
                             precursor_ion_tol = list(value=15,units='ppm'),
                             product_ions_tol = list(value = 5,units='ppm'),
                             ignore_precursor_ion_tol = list(value=15,units='ppm')
)

SimMsMs <- SimilaritySearchMsmsHybrid(query,libraries=spectral_libraries,
                              precursor_ion_tol = list(value=15,units='ppm'),
                              product_ions_tol = list(value = 5,units='ppm'),
                              ignore_precursor_ion_tol = list(value=15,units='ppm'))
SimMsMs
                              