use crate::case::lower;
use crate::snowball::{turkish_stemmer, SnowballEnv};

/// The Snowball Turkish stem of `word` (spec 08), identical to libstemmer.
/// The word is lowercased with the Turkish rules first.
pub fn stem(word: &str) -> String {
    if word.is_empty() {
        return String::new();
    }
    let low = lower(word);
    let mut env = SnowballEnv::create(&low);
    turkish_stemmer::stem(&mut env);
    env.get_current().into_owned()
}
