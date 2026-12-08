import sys
import pytest
from sqlalchemy.orm import Session

from models.commodity_category import CommodityCategory
from models.country import Country

# from models.currency import Currency
# from models.commodity import Commodity
# from models.business_unit import BusinessUnit
# from models.organisation import Organisation
# from models.tag import Tag
# from models.region import Region
# from models.country_region import CountryRegion
# from models.living_income_benchmark import LivingIncomeBenchmark
# from models.cpi import Cpi
# from models.question import Question
# from models.commodity_category_question import CommodityCategoryQuestion

# from seeder.country import seeder_country
# from seeder.commodity import seeder_commodity
# from seeder.business_unit import seeder_business_unit
# from seeder.organisation import seeder_organisation
# from seeder.tag import seeder_tag
# from seeder.region import seeder_region
# from seeder.benchmark import seeder_benchmark
# from seeder.question import seeder_question

pytestmark = pytest.mark.asyncio
sys.path.append("..")


class TestSeederMaster:
    @pytest.mark.asyncio
    async def test_seeder_master(self, session: Session) -> None:
        commodity_categories = session.query(CommodityCategory).all()
        commodity_categories = [
            {
                **val.serialize_with_commodities,
                "commodities": sorted(
                    val.serialize_with_commodities["commodities"],
                    key=lambda x: x["id"],
                ),
            }
            for val in commodity_categories
        ]
        assert commodity_categories == [
            {
                "id": 1,
                "name": "Grains",
                "commodities": [
                    {"id": 1, "name": "Test Wheat"},
                    {"id": 2, "name": "Test Rice"},
                    {"id": 3, "name": "Test Corn"},
                ],
            },
            {
                "id": 2,
                "name": "Nuts",
                "commodities": [
                    {"id": 4, "name": "Almonds"},
                    {"id": 5, "name": "Walnuts"},
                    {"id": 6, "name": "Pecans"},
                ],
            },
            {
                "id": 100,
                "name": "Crop",
                "commodities": [
                    {"id": 1000, "name": "Coffee"},
                    {"id": 1001, "name": "Tea"},
                    {"id": 1002, "name": "Wheat"},
                    {"id": 1003, "name": "Rice / Paddy"},
                    {"id": 1004, "name": "Cocoa"},
                    {"id": 1005, "name": "Maize"},
                    {"id": 1006, "name": "Cassava"},
                    {"id": 1010, "name": "Cotton"},
                    {"id": 1011, "name": "Sorghum"},
                    {"id": 1012, "name": "Bell pepper / capsicum"},
                    {"id": 1013, "name": "Pineapple"},
                    {"id": 1014, "name": "Cashew"},
                    {"id": 1015, "name": "Macadamia"},
                    {"id": 1016, "name": "Mango"},
                    {"id": 1017, "name": "Oil palm (FFB)"},
                    {"id": 1019, "name": "Vanilla"},
                    {"id": 1020, "name": "Beans"},
                    {"id": 1021, "name": "Chilli"},
                    {"id": 1022, "name": "Fonio"},
                    {"id": 1023, "name": "Ginger"},
                    {"id": 1024, "name": "Cumin"},
                    {"id": 1025, "name": "Millet"},
                    {"id": 1026, "name": "Onion"},
                    {"id": 1027, "name": "Potato"},
                    {"id": 1028, "name": "Rubber"},
                    {"id": 1029, "name": "Sunflower"},
                    {"id": 1030, "name": "Tomato"},
                    {"id": 1031, "name": "Mint"},
                    {"id": 1032, "name": "Coriander"},
                    {"id": 1034, "name": "Turmeric"},
                    {"id": 1035, "name": "Vegetables"},
                    {"id": 1036, "name": "Soybean"},
                    {"id": 1037, "name": "Nuts"},
                    {"id": 1038, "name": "Black Pepper"},
                    {"id": 1039, "name": "Peas (sugar snap, mangetout)"},
                    {"id": 1040, "name": "Corn"},
                    {"id": 1045, "name": "Avocado"},
                    {"id": 1046, "name": "Fruit trees"},
                    {"id": 1047, "name": "Plantain"},
                    {"id": 1049, "name": "Banana"},
                    {"id": 1050, "name": "Barley"},
                    {"id": 1051, "name": "Berries"},
                    {"id": 1052, "name": "Cardamom"},
                    {"id": 1053, "name": "Chickpea"},
                    {"id": 1054, "name": "Cinnamon"},
                    {"id": 1055, "name": "Citrus (orange, lemon, lime)"},
                    {"id": 1056, "name": "Cloves"},
                    {"id": 1057, "name": "Coconut"},
                    {"id": 1058, "name": "Cowpea"},
                    {"id": 1059, "name": "Cut flowers"},
                    {"id": 1060, "name": "Garlic"},
                    {"id": 1061, "name": "Grapes"},
                    {"id": 1062, "name": "Green / French beans"},
                    {"id": 1063, "name": "Groundnut / peanut"},
                    {"id": 1064, "name": "Hibiscus"},
                    {"id": 1065, "name": "Lentil"},
                    {"id": 1066, "name": "Nutmeg"},
                    {"id": 1067, "name": "Papaya"},
                    {"id": 1068, "name": "Passion fruit"},
                    {"id": 1069, "name": "Pigeon pea"},
                    {"id": 1070, "name": "Rapeseed / canola"},
                    {"id": 1071, "name": "Rooibos"},
                    {"id": 1072, "name": "Sesame"},
                    {"id": 1073, "name": "Shea"},
                    {"id": 1074, "name": "Sugarcane"},
                    {"id": 1075, "name": "Sweet potato"},
                    {"id": 1076, "name": "Teff"},
                    {"id": 1077, "name": "Yam"},
                ],
            },
            {
                "id": 101,
                "name": "Aquaculture",
                "commodities": [
                    {"id": 1007, "name": "Tilapia"},
                    {"id": 1033, "name": "Catfish"},
                    {"id": 1041, "name": "Shrimp"},
                    {"id": 1042, "name": "Salmon"},
                    {"id": 1078, "name": "Pangasius"},
                ],
            },
            {
                "id": 102,
                "name": "Livestock",
                "commodities": [
                    {"id": 1008, "name": "Pigs"},
                    {"id": 1009, "name": "Chickens"},
                    {"id": 1043, "name": "Cattle"},
                    {"id": 1044, "name": "Bees"},
                    {"id": 1079, "name": "Dairy / milk"},
                    {"id": 1080, "name": "Honey"},
                    {"id": 1081, "name": "Poultry / eggs"},
                ],
            },
            {
                "id": 103,
                "name": "Timber",
                "commodities": [
                    {"id": 1018, "name": "Trees for timber"},
                    {"id": 1048, "name": "NTFP"},
                    {"id": 1082, "name": "Timber / forestry products"},
                ],
            },
        ]

        countries = (
            session.query(Country).filter(Country.parent.is_(None)).all()
        )
        countries = [c.serialize for c in countries]
        assert countries == [
            {
                "id": 1,
                "parent": None,
                "name": "Indonesia",
                "children": [
                    {"id": 2, "parent": 1, "name": "Bali", "children": []},
                    {"id": 3, "parent": 1, "name": "Lombok", "children": []},
                ],
            },
            {
                "id": 4,
                "parent": None,
                "name": "India",
                "children": [
                    {"id": 5, "parent": 4, "name": "Delhi", "children": []},
                    {"id": 6, "parent": 4, "name": "Mumbai", "children": []},
                ],
            },
        ]

    # @pytest.mark.asyncio
    # async def test_seeder_country(self, session: Session) -> None:
    #     seeder_country(session=session)
    #     countries_count = session.query(Country).count()
    #     assert countries_count == 10
    #     currency_count = session.query(Currency).count()
    #     assert currency_count == 10

    # @pytest.mark.asyncio
    # async def test_seeder_commodity(self, session: Session) -> None:
    #     seeder_commodity(session=session)
    #     commodity_category_count = session.query(CommodityCategory).count()
    #     assert commodity_category_count == 3
    #     commodity_count = session.query(Commodity).count()
    #     assert commodity_count == 11

    # @pytest.mark.asyncio
    # async def test_seeder_business_unit_org_tag(
    # self, session: Session) -> None:
    #     seeder_business_unit(session=session)
    #     business_unit_count = session.query(BusinessUnit).count()
    #     assert business_unit_count == 5

    #     seeder_organisation(session=session)
    #     org_count = session.query(Organisation).count()
    #     assert org_count == 0

    #     seeder_tag(session=session)
    #     tag_count = session.query(Tag).count()
    #     assert tag_count == 0

    # @pytest.mark.asyncio
    # async def test_seeder_region(self, session: Session) -> None:
    #     seeder_region(session=session)
    #     region_count = session.query(Region).count()
    #     assert region_count == 0
    #     country_region_count = session.query(CountryRegion).count()
    #     assert country_region_count == 0

    # @pytest.mark.asyncio
    # async def test_seeder_benchmark(self, session: Session) -> None:
    #     seeder_benchmark(session=session)
    #     benchmark_count = session.query(LivingIncomeBenchmark).count()
    #     assert benchmark_count == 0
    #     cpi_count = session.query(Cpi).count()
    #     assert cpi_count == 0

    # @pytest.mark.asyncio
    # async def test_seeder_question(self, session: Session) -> None:
    #     seeder_question(session=session)
    #     question_count = session.query(Question).count()
    #     assert question_count == 0
    #     category_question = session.query(CommodityCategoryQuestion).count()
    #     assert category_question == 0
