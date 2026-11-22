"""
A set of database queries to retrieve essential information about the Atlas
"""
from sqlalchemy import create_engine
import geopandas as gpd
import pandas as pd

engine = create_engine("postgresql://niamoto:niamoto@localhost:5432/atlas_tsetse")

#######################################
#### Get administrative boundaries ####
#######################################

def get_regions():
    regions = gpd.read_postgis(
        "SELECT * FROM region;", engine, geom_col="geometry"
    )
    return regions

def get_prefectures(region_id):
    prefectures = gpd.read_postgis(
        "SELECT * FROM prefecture WHERE region_id = {};".format(region_id), engine, geom_col="geometry"
    )
    return prefectures

def get_all_prefectures():
    prefectures = gpd.read_postgis(
        "SELECT * FROM prefecture;", engine, geom_col="geometry"
    )
    return prefectures

################################
#### Get country level data ####
################################

def get_all_traps():
    traps = gpd.read_postgis(
        """
        SELECT code, start_date, end_date, MIN(locality.name) as locality_name,
               MIN(sous_prefecture.id) as sous_prefecture_id, MIN(prefecture.id) as prefecture_id,
               MIN(prefecture.region_id) as region_id, location, SUM(tsetse_catch.count) as total_tsetse FROM tsetse_trap
        INNER JOIN locality ON locality.id = tsetse_trap.locality_id
        INNER JOIN sous_prefecture ON sous_prefecture.id = locality.sous_prefecture_id
        INNER JOIN prefecture ON prefecture.id = sous_prefecture.prefecture_id
        LEFT JOIN tsetse_catch ON tsetse_catch.trap_id = tsetse_trap.id
            WHERE tsetse_catch.trap_id IS NOT NULL
        GROUP BY tsetse_trap.id;
        """, engine, geom_col="location"
    )
    return traps

def get_all_follow_up():
    traps = pd.read_sql(
        """
        SELECT trap_code as code, start_date, end_date, SUM(tsetse_catch.count) as total_tsetse FROM tsetse_catch
        LEFT JOIN tsetse_trap_follow_up ON tsetse_catch.follow_up_id = tsetse_trap_follow_up.id
            WHERE tsetse_catch.follow_up_id IS NOT NULL
        GROUP BY tsetse_trap_follow_up.id;
        """, engine
    )
    return traps

def get_total_tsetse_species():
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT tsetse_catch.species) as nb_species FROM tsetse_catch
        WHERE tsetse_catch.count > 0;
        """, engine
    )
    return res["nb_species"].iloc[0]

def get_total_number_of_habitats():
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT habitat.vegetation) as nb_habitats FROM habitat;
        """, engine
    )
    return res["nb_habitats"].iloc[0]

def get_total_number_of_plants_identifications():
    res = pd.read_sql(
        """
        SELECT COUNT(*) as nb_rows FROM trap_plant_species;
        """, engine
    )
    return res["nb_rows"].iloc[0]

def get_all_plants_species():
    res = pd.read_sql(
        """
        SELECT taxon.*, COUNT(trap_plant_species.trap_id) as nb_occurrences FROM taxon
            INNER JOIN trap_plant_species ON trap_plant_species.taxon_id = taxon.id
            GROUP BY taxon.id;
        """, engine
    )
    res.fillna("", inplace=True)
    res["powo"] = res["id"].apply(lambda x: get_powo_url(x))
    return res


###############################
#### Get region level data ####
###############################

def get_region_traps(region_id):
    traps = gpd.read_postgis(
        """
        SELECT code, start_date, end_date, MIN(locality.name) as locality_name, location,
                SUM(tsetse_catch.count) as total_tsetse FROM tsetse_trap
            INNER JOIN locality ON locality.id = tsetse_trap.locality_id
            INNER JOIN sous_prefecture ON sous_prefecture.id = locality.sous_prefecture_id
            INNER JOIN prefecture ON prefecture.id = sous_prefecture.prefecture_id
            LEFT JOIN tsetse_catch ON tsetse_catch.trap_id = tsetse_trap.id
            WHERE prefecture.region_id = {}
            GROUP BY tsetse_trap.id;
        """.format(region_id), engine, geom_col="location"
    )
    return traps

def get_region_tsetse_species(region_id):
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT tsetse_catch.species) as nb_species FROM tsetse_catch
            INNER JOIN tsetse_trap ON tsetse_trap.id = tsetse_catch.trap_id
            INNER JOIN locality ON locality.id = tsetse_trap.locality_id
            INNER JOIN sous_prefecture ON sous_prefecture.id = locality.sous_prefecture_id
            INNER JOIN prefecture ON prefecture.id = sous_prefecture.prefecture_id
            WHERE prefecture.region_id = {} AND tsetse_catch.count > 0;
        """.format(region_id), engine
    )
    return res["nb_species"].iloc[0]


def get_region_number_of_habitats(region_id):
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT habitat.vegetation) as nb_habitats FROM habitat
            INNER JOIN tsetse_trap ON habitat.trap_id = tsetse_trap.id
            INNER JOIN locality ON tsetse_trap.locality_id = locality.id
            INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
            INNER JOIN prefecture ON sous_prefecture.prefecture_id = prefecture.id
            WHERE prefecture.region_id = {};
        """.format(region_id), engine
    )
    return res["nb_habitats"].iloc[0]

def get_region_number_of_plants_identifications(region_id):
    res = pd.read_sql(
        """
        SELECT COUNT(*) as nb_rows FROM trap_plant_species
            INNER JOIN tsetse_trap ON trap_plant_species.trap_id = tsetse_trap.id
            INNER JOIN locality ON tsetse_trap.locality_id = locality.id
            INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
            INNER JOIN prefecture ON sous_prefecture.prefecture_id = prefecture.id
            WHERE prefecture.region_id = {};
        """.format(region_id), engine
    )
    return res["nb_rows"].iloc[0]

def get_region_plants_species(region_id):
    res = pd.read_sql(
        """
        SELECT taxon.*, COUNT(trap_plant_species.trap_id) as nb_occurrences FROM taxon
            INNER JOIN trap_plant_species ON trap_plant_species.taxon_id = taxon.id
            INNER JOIN tsetse_trap ON trap_plant_species.trap_id = tsetse_trap.id
            INNER JOIN locality ON tsetse_trap.locality_id = locality.id
            INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
            INNER JOIN prefecture ON sous_prefecture.prefecture_id = prefecture.id
            WHERE prefecture.region_id = {}
            GROUP BY taxon.id;
        """.format(region_id), engine
    )
    res.fillna("", inplace=True)
    res["powo"] = res["id"].apply(lambda x: get_powo_url(x))
    return res

###################################
#### Get prefecture level data ####
###################################

def get_prefecture_traps(prefecture_id):
    traps = gpd.read_postgis(
        """
        SELECT code, start_date, end_date, MIN(locality.name) as locality_name, location,
            SUM(tsetse_catch.count) as total_tsetse FROM tsetse_trap
            INNER JOIN locality ON locality.id = tsetse_trap.locality_id
            INNER JOIN sous_prefecture ON sous_prefecture.id = locality.sous_prefecture_id
            LEFT JOIN tsetse_catch ON tsetse_catch.trap_id = tsetse_trap.id
            WHERE sous_prefecture.prefecture_id = {}
            GROUP BY tsetse_trap.id;
        """.format(prefecture_id), engine, geom_col="location"
    )
    return traps

def get_prefecture_tsetse_species(prefecture_id):
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT tsetse_catch.species) as nb_species FROM tsetse_catch
            INNER JOIN tsetse_trap ON tsetse_trap.id = tsetse_catch.trap_id
            INNER JOIN locality ON locality.id = tsetse_trap.locality_id
            INNER JOIN sous_prefecture ON sous_prefecture.id = locality.sous_prefecture_id
            WHERE sous_prefecture.prefecture_id = {} AND tsetse_catch.count > 0;
        """.format(prefecture_id), engine
    )
    return res["nb_species"].iloc[0]

def get_prefecture_number_of_habitats(prefecture_id):
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT habitat.vegetation) as nb_habitats FROM habitat
            INNER JOIN tsetse_trap ON habitat.trap_id = tsetse_trap.id
            INNER JOIN locality ON tsetse_trap.locality_id = locality.id
            INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
            WHERE sous_prefecture.prefecture_id = {};
        """.format(prefecture_id), engine
    )
    return res["nb_habitats"].iloc[0]

def get_prefecture_number_of_plants_identifications(prefecture_id):
    res = pd.read_sql(
        """
        SELECT COUNT(*) as nb_rows FROM trap_plant_species
            INNER JOIN tsetse_trap ON trap_plant_species.trap_id = tsetse_trap.id
            INNER JOIN locality ON tsetse_trap.locality_id = locality.id
            INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
            WHERE sous_prefecture.prefecture_id = {};
        """.format(prefecture_id), engine
    )
    return res["nb_rows"].iloc[0]

def get_prefecture_plants_species(prefecture_id):
    res = pd.read_sql(
        """
        SELECT taxon.*, COUNT(trap_plant_species.trap_id) as nb_occurrences FROM taxon
            INNER JOIN trap_plant_species ON trap_plant_species.taxon_id = taxon.id
            INNER JOIN tsetse_trap ON trap_plant_species.trap_id = tsetse_trap.id
            INNER JOIN locality ON tsetse_trap.locality_id = locality.id
            INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
            WHERE sous_prefecture.prefecture_id = {}
            GROUP BY taxon.id;
        """.format(prefecture_id), engine
    )
    res.fillna("", inplace=True)
    res["powo"] = res["id"].apply(lambda x: get_powo_url(x))
    return res

#############################
#### Get trap level data ####
#############################

def get_trap(trap_key):
    res = gpd.read_postgis(
        """
            SELECT tsetse_trap.*, habitat.*, tsetse_catch.sex, SUM(tsetse_catch.count) as total_tsetse FROM tsetse_trap
                LEFT JOIN habitat ON tsetse_trap.id = habitat.trap_id
                LEFT JOIN tsetse_catch ON tsetse_catch.trap_id = tsetse_trap.id
            WHERE tsetse_trap.code = '{}'
            GROUP BY (tsetse_trap.id, habitat.trap_id, tsetse_catch.sex);
        """.format(trap_key), engine, geom_col="location"
    )
    res.drop(columns=["notes"], inplace=True)
    res["nb_male"] = res[res["sex"] == "male"]["total_tsetse"].iloc[0]
    res["nb_female"] = res[res["sex"] == "female"]["total_tsetse"].iloc[0]
    res["total_tsetse"] = res["total_tsetse"].sum()
    res.drop(columns=["sex"], inplace=True)
    return res.iloc[0:1]

def get_trap_follow_up(trap_key):
    res = pd.read_sql(
        """
        SELECT trap_code as code, start_date, MIN(end_date), tsetse_catch.sex, SUM(tsetse_catch.count) as total_tsetse FROM tsetse_catch
        LEFT JOIN tsetse_trap_follow_up ON tsetse_catch.follow_up_id = tsetse_trap_follow_up.id
            WHERE tsetse_catch.follow_up_id IS NOT NULL AND tsetse_trap_follow_up.trap_code = '{}'
        GROUP BY (tsetse_trap_follow_up.trap_code, tsetse_trap_follow_up.start_date, tsetse_catch.sex);
        """.format(trap_key), engine
    )
    if len(res) > 0:
        dates = sorted(res["start_date"].unique(), reverse=True)
        df = pd.DataFrame({
            "code": [trap_key for i in range(len(dates))],
            "start_date": dates,
            "nb_male": [sum(res[(res["start_date"] == d) & (res["sex"] == 'male')]["total_tsetse"]) for d in dates],
            "nb_female": [sum(res[(res["start_date"] == d) & (res["sex"] == 'female')]["total_tsetse"]) for d in dates],
            "total_tsetse": [sum(res[res["start_date"] == d]["total_tsetse"]) for d in dates],
        })
        return df.to_dict(orient="records")
    return []

def get_trap_general_info(trap_key):
    res = pd.read_sql(
        """
            SELECT tsetse_trap.start_date as start_date, tsetse_trap.collectors as collectors, locality.name as locality, prefecture.name as prefecture, region.name as region FROM tsetse_trap
                INNER JOIN locality ON tsetse_trap.locality_id = locality.id
                INNER JOIN sous_prefecture ON locality.sous_prefecture_id = sous_prefecture.id
                INNER JOIN prefecture ON sous_prefecture.prefecture_id = prefecture.id
                INNER JOIN region ON prefecture.region_id = region.id
            WHERE tsetse_trap.code = '{}';
        """.format(trap_key), engine
    )
    return res

def get_trap_plant_species(trap_key):
    res = pd.read_sql(
        """
            SELECT trap_plant_species.*, taxon.* FROM trap_plant_species
                INNER JOIN taxon ON trap_plant_species.taxon_id = taxon.id
                INNER JOIN tsetse_trap ON trap_plant_species.trap_id = tsetse_trap.id
            WHERE tsetse_trap.code = '{}';
        """.format(trap_key), engine
    )
    res.fillna("", inplace=True)
    res["powo"] = res["id"].apply(lambda x: get_powo_url(x))
    return res

def get_trap_tsetse_species(trap_code):
    res = pd.read_sql(
        """
        SELECT COUNT(DISTINCT tsetse_catch.species) as nb_species FROM tsetse_catch
            INNER JOIN tsetse_trap ON tsetse_trap.id = tsetse_catch.trap_id
            WHERE tsetse_trap.code = '{}' AND tsetse_catch.count > 0;
        """.format(trap_code), engine
    )
    return res["nb_species"].iloc[0]

def get_trap_tsetse_males(trap_code):
    res = pd.read_sql(
        """
        SELECT count as nb_male FROM tsetse_catch
            INNER JOIN tsetse_trap ON tsetse_trap.id = tsetse_catch.trap_id
            WHERE tsetse_trap.code = '{}' AND tsetse_catch.sex = 'male';
        """.format(trap_code), engine
    )
    return res["nb_male"].iloc[0]

def get_trap_tsetse_females(trap_code):
    res = pd.read_sql(
        """
        SELECT count as nb_female FROM tsetse_catch
            INNER JOIN tsetse_trap ON tsetse_trap.id = tsetse_catch.trap_id
            WHERE tsetse_trap.code = '{}' AND tsetse_catch.sex = 'female';
        """.format(trap_code), engine
    )
    return res["nb_female"].iloc[0]

################
#### Helper ####
################

def get_numeric_level(df, key):
    correspondence = {
        "very_low": 0,
        "low": 1,
        "moderate": 2,
        "high": 3,
        "very_high": 4,
        None: None
    }
    res = df[key].apply(lambda x: correspondence[x]).iloc[0]
    return res

def get_powo_url(taxon_id):
    return "https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:{}".format(taxon_id)

labels = {
    'urban_populated': "Zone urbaine",
    'rural_populated': "Zone rurale",
    'agricultural': "Zone agricole",
    'forest_dominated': "Zone forestière",
    'woodland_dominated': "Zone boisée",
    'grassland_dominated': "Zone de prairie",
    'rain_forest': "Forêt humide",
    'short_forest': "Forêt basse",
    'gallery_forest': "Forêt galerie",
    'woodland': "Forêt claire",
    'bushland': "Formation buissonnante",
    'thicket': "Fourré",
    'shrubland': "Formation arbustive",
    'grassland': "Formation herbeuse",
    'wooded_grassland': "Formation herbeuse boisée",
    'mangrove': "Mangrove",
    'lowland': "Bas-fond",
    'swamp': "Marais",
    'palm_plantation': "Palmeraie",
    'timber_plantation': "Plantation sylvicole",
    'hevea_plantation': "Plantation d'hévea",
    'fruit_tree_plantation': "Vergers",
    'agroforestry': "Agroforesterie",
    'banana_plantation': "Bananeraie",
    'vegetable_field': "Maraichage",
    'rice_field': "Rizière",
    'cultivated_lowland': "Bas-fond cultivé",
    'fallow': "Jachère",
    'sandy': "Sableux",
    'clayey': "Argileux",
    'silty': "Limoneux",
    'sandy_clay': "Sablo-limoneux",
    'clayey_sand': "Argilo-sableux",
    'silty_clay': "Limono-argileux",
    'clayey_silt': "Argilo-limoneux",
    'sandy_silt': "Sablo-limoneux",
    'silty_sand': "Limono-sableux",
    'lateritic': "Latéritique",
    'rocky': "Rocheux",
    'hydromorphic': "Hydromorphique",
    'silty_rock': "Limono-rocheux",
    'very_low': "Très faible",
    'low': "Faible",
    'moderate': "Modéré",
    'high': "Élevé",
    'very_high': "Très élevé",
    True: "Oui",
    False: "Non",
    None: "Inconnu",
}

def translate_label(text):
    if text in labels:
        return labels[text]
    return text