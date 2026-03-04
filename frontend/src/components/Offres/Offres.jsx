import { Search, Briefcase, Users } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { useState, useEffect } from "react";
import Job_card from "../Job_card/Job_card";
import api from "../../api/api";
const LIMIT = 20;

function Offres() {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [searchParamsURL] = useSearchParams();

  const [searchParams, setSearchParams] = useState({
    q: searchParamsURL.get("q") || "",
    localisation: searchParamsURL.get("localisation") || "",
    type_contrat: searchParamsURL.get("type_contrat") || "",
  });

  const [user] = useState(() => {
    const storedUser = localStorage.getItem("utilisateur");
    return storedUser ? JSON.parse(storedUser) : null;
  });

  const fetchJobs = async (params = {}, currentPage = 0) => {
    setLoading(true);
    try {
      const response = await api.get("/jobs/", {
        params: { ...params, limit: LIMIT, offset: currentPage * LIMIT },
      });
      setJobs(response.data.results);
      setTotal(response.data.total);
    } catch (error) {
      console.error("Erreur lors de la récupération des offres :", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs(
      {
        q: searchParamsURL.get("q") || "",
        localisation: searchParamsURL.get("localisation") || "",
        type_contrat: searchParamsURL.get("type_contrat") || "",
      },
      0,
    );
  }, [searchParamsURL]);

  const handleSearch = (e) => {
    e.preventDefault();
    setPage(0);
    fetchJobs(searchParams, 0);
  };

  const handlePrev = () => {
    const newPage = page - 1;
    setPage(newPage);
    fetchJobs(searchParams, newPage);
  };

  const handleNext = () => {
    const newPage = page + 1;
    setPage(newPage);
    fetchJobs(searchParams, newPage);
  };

  return (
    <div className="flex-col bg-white px-4 sm:px-1 md:px-8 lg:px-1 py-6 sm:py-10 lg:py-5">
      {/* Header */}
      <header className="bg-white/9 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center gap-2">
              <Search className="w-8 h-8 text-blue-600" />
              <span className="text-xl font-bold text-gray-900">JOBPILOT</span>
            </div>
            <div className="flex items-center gap-5">
              <Link
                to="/accueil"
                className="px-6 py-2.5 text-gray-700 hover:text-blue-700 hover:underline transition-colors"
              >
                Accueil
              </Link>
              <Link
                to="/Offres"
                className="px-6 py-2.5 text-gray-700 hover:text-blue-700 hover:underline transition-colors"
              >
                Offres d'emploi
              </Link>
              <Link
                to="/profile"
                className="px-6 py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Consulter son profil
              </Link>
            </div>
          </div>
        </div>
      </header>

      <div className="min-h-screen bg-gray-90">
        {/* Hero Section */}
        {user && (
          <div className="bg-gradient-to-r from-white-100 via-indigo-300 to-white py-1">
            <div className="max-w-7xl mx-auto px-6 py-8 text-center sm:text-left">
              <h1 className="text-4xl font-bold text-gray-900">
                👋 Bonjour, <span className="text-blue-600">{user.prenom}</span>
              </h1>
              <p className="mt-3 text-gray-700 text-lg">
                Découvrez les meilleures opportunités adaptées à votre profil.
              </p>
            </div>
          </div>
        )}

        {/* Barre de recherche */}
        <div className="max-w-7xl mx-auto px-6 py-6">
          <form
            onSubmit={handleSearch}
            className="bg-white rounded-2xl shadow-md border border-gray-100 p-4 flex flex-col gap-3"
          >
            <div className="flex flex-col sm:flex-row gap-3">
              {/* Mots-clés */}
              <div className="flex items-center gap-2 border border-gray-200 rounded-xl px-4 py-3 flex-1">
                <Search className="w-5 h-5 text-gray-400 shrink-0" />
                <input
                  type="text"
                  placeholder="Poste, compétence, entreprise..."
                  className="w-full outline-none text-gray-700 text-sm"
                  value={searchParams.q}
                  onChange={(e) =>
                    setSearchParams({ ...searchParams, q: e.target.value })
                  }
                />
              </div>

              {/* Localisation */}
              <div className="flex items-center gap-2 border border-gray-200 rounded-xl px-4 py-3 flex-1">
                <Briefcase className="w-5 h-5 text-gray-400 shrink-0" />
                <input
                  type="text"
                  placeholder="Ville, région..."
                  className="w-full outline-none text-gray-700 text-sm"
                  value={searchParams.localisation}
                  onChange={(e) =>
                    setSearchParams({
                      ...searchParams,
                      localisation: e.target.value,
                    })
                  }
                />
              </div>

              {/* Type de contrat */}
              <div className="flex items-center gap-2 border border-gray-200 rounded-xl px-4 py-3 flex-1">
                <Users className="w-5 h-5 text-gray-400 shrink-0" />
                <select
                  className="w-full outline-none text-gray-700 text-sm bg-white"
                  value={searchParams.type_contrat}
                  onChange={(e) =>
                    setSearchParams({
                      ...searchParams,
                      type_contrat: e.target.value,
                    })
                  }
                >
                  <option value="">Type de contrat</option>
                  <option value="CDI">CDI</option>
                  <option value="CDD">CDD</option>
                  <option value="Stage">Stage</option>
                  <option value="Alternance">Alternance</option>
                  <option value="Freelance">Freelance</option>
                </select>
              </div>

              {/* Bouton recherche */}
              <button
                type="submit"
                className="px-6 py-3 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition-colors font-medium text-sm flex items-center gap-2"
              >
                <Search className="w-4 h-4" />
                Rechercher
              </button>
            </div>
          </form>
        </div>

        {/* Jobs Section */}
        <section className="max-w-8xl mx-auto px-10 py-6">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-8 gap-2">
            <h2 className="text-3xl font-bold text-gray-900">
              Positions Disponibles
            </h2>
            <span className="text-gray-500 text-sm sm:text-base">
              {total} offres trouvées
            </span>
          </div>

          {loading ? (
            <div className="text-center py-12 text-gray-500">
              Chargement des offres...
            </div>
          ) : jobs.length === 0 ? (
            <div className="text-center py-12 text-gray-500">
              Aucune offre trouvée pour ces critères.
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {jobs.map((job) => (
                <Job_card key={job.id_offre} job={job} />
              ))}
            </div>
          )}

          {/* Pagination */}
          {total > LIMIT && (
            <div className="flex justify-center items-center gap-4 mt-10">
              <button
                onClick={handlePrev}
                disabled={page === 0}
                className="px-5 py-2 bg-blue-600 text-white rounded-lg disabled:opacity-40 hover:bg-blue-700 transition-colors"
              >
                ← Précédent
              </button>
              <span className="text-gray-600 font-medium">
                Page {page + 1} / {Math.ceil(total / LIMIT)}
              </span>
              <button
                onClick={handleNext}
                disabled={(page + 1) * LIMIT >= total}
                className="px-5 py-2 bg-blue-600 text-white rounded-lg disabled:opacity-40 hover:bg-blue-700 transition-colors"
              >
                Suivant →
              </button>
            </div>
          )}
        </section>
      </div>

      {/* Footer */}
      <footer className="mt-auto bg-gray-50 border-t border-gray-200 text-center py-6 text-gray-500 text-sm">
        &copy; 2026 JOBPILOT. Tous droits réservés.
      </footer>
    </div>
  );
}

export default Offres;
