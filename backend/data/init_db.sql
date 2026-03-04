-- ============================================================================
-- JOBPILOT - SCHÉMA BASE DE DONNÉES PRODUCTION
-- Version: 1.0
-- Date: 2025-03-04
-- ============================================================================

-- ============================================================================
-- 1. INITIALISATION
-- ============================================================================

DROP SCHEMA IF EXISTS app CASCADE;
CREATE SCHEMA app;

CREATE EXTENSION IF NOT EXISTS citext;

-- ============================================================================
-- 2. RÉFÉRENTIEL DES COMPÉTENCES (Source unique de vérité)
-- ============================================================================

CREATE TABLE app.skills (
    id_skill SERIAL PRIMARY KEY,
    nom CITEXT UNIQUE NOT NULL,  
    categorie VARCHAR(100),
    date_creation TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_skills_nom ON app.skills(nom);
CREATE INDEX idx_skills_categorie ON app.skills(categorie);

-- ============================================================================
-- 3. UTILISATEURS ET AUTHENTIFICATION
-- ============================================================================

CREATE TABLE app.utilisateurs (
    id_utilisateur SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    pseudo VARCHAR(100) UNIQUE NOT NULL,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    mdp_hash VARCHAR(255) NOT NULL,
    date_creation TIMESTAMP DEFAULT NOW(),
    date_derniere_connexion TIMESTAMP  
);

CREATE INDEX idx_utilisateurs_email ON app.utilisateurs(email);  
CREATE INDEX idx_utilisateurs_pseudo ON app.utilisateurs(pseudo);

-- ============================================================================
-- 4. PROFILS CANDIDATS
-- ============================================================================

CREATE TABLE app.candidate_profile (
    id_profil SERIAL PRIMARY KEY,
    id_utilisateur INT UNIQUE NOT NULL,  
    titre_professionnel VARCHAR(150) NOT NULL,
    annees_experience INT DEFAULT 0 CHECK (annees_experience >= 0),  
    date_disponibilite DATE NOT NULL,
    type_contrat_recherche VARCHAR(50),
    salaire_min_souhaite INT CHECK (salaire_min_souhaite > 0),  
    cv_path VARCHAR(500),
    linkedin_url VARCHAR(255),
    date_maj TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_utilisateur) REFERENCES app.utilisateurs(id_utilisateur) ON DELETE CASCADE
);

-- ============================================================================
-- 5. COMPÉTENCES DES CANDIDATS
-- ============================================================================

CREATE TABLE app.user_skill (
    id_user_skill SERIAL PRIMARY KEY,
    id_profil INT NOT NULL,
    id_skill INT NOT NULL,
    niveau VARCHAR(50) NOT NULL,
    date_ajout TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  
    FOREIGN KEY (id_profil) REFERENCES app.candidate_profile(id_profil) ON DELETE CASCADE,
    FOREIGN KEY (id_skill) REFERENCES app.skills(id_skill) ON DELETE CASCADE,
    CONSTRAINT unique_user_skill UNIQUE (id_profil, id_skill)  
);

CREATE INDEX idx_user_skill_profil ON app.user_skill(id_profil);

-- ============================================================================
-- 6. OFFRES D'EMPLOI
-- ============================================================================

CREATE TABLE app.job_offer (
    id_offre SERIAL PRIMARY KEY,
    titre VARCHAR(255) NOT NULL,
    entreprise VARCHAR(255) NOT NULL,
    external_id VARCHAR(255) UNIQUE NOT NULL,
    description TEXT,
    localisation VARCHAR(255),
    type_contrat VARCHAR(255),
    salaire VARCHAR(255),  
    date_publication TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    url_origine VARCHAR(500),
    source VARCHAR(50) DEFAULT 'france_travail',
    est_active BOOLEAN DEFAULT TRUE,
    date_maj TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_job_offer_external_id ON app.job_offer(external_id);
CREATE INDEX idx_job_offer_active ON app.job_offer(est_active);
CREATE INDEX idx_job_offer_type_contrat ON app.job_offer(type_contrat);
CREATE INDEX idx_job_offer_localisation ON app.job_offer(localisation);

-- ============================================================================
-- 7. COMPÉTENCES REQUISES PAR LES OFFRES
-- ============================================================================

CREATE TABLE app.job_offer_skills (
    id_offre INT NOT NULL,
    id_skill INT NOT NULL,
    PRIMARY KEY (id_offre, id_skill),
    FOREIGN KEY (id_offre) REFERENCES app.job_offer(id_offre) ON DELETE CASCADE,
    FOREIGN KEY (id_skill) REFERENCES app.skills(id_skill) ON DELETE CASCADE
);

CREATE INDEX idx_job_offer_skills_offre ON app.job_offer_skills(id_offre);
CREATE INDEX idx_job_offer_skills_skill ON app.job_offer_skills(id_skill);

