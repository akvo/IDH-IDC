import pytest
import pandas as pd
from sqlalchemy.orm import Session

from models.academy import (
    AcademyTag,
    AcademyResource,
    AcademyResourceType,
    AcademyGlossaryTerm,
    AcademyGlossaryTermType,
    AcademyModule,
    AcademyChapter,
    AcademyTagRelation,
    AcademyUserChapterProgress,
    AcademyChapterProgressStatus,
)
from models.organisation import Organisation
from models.user import User, UserRole
from seeder.academy import (
    seed_academy,
    sync_table_sequence,
    load_csv,
    load_curriculum,
    run,
    DEFAULT_TAGS,
    DEFAULT_MODULES,
    DEFAULT_CHAPTERS,
    DEFAULT_TAG_RELATIONS,
    DEFAULT_RESOURCES,
    DEFAULT_GLOSSARY_TERMS,
)

CURRICULUM_HEADER = (
    "module_number,module_title,module_description,module_icon_theme,"
    "module_tags,chapter_number,chapter_title,estimated_minutes,"
    "chapter_tags,intro\n"
)


@pytest.fixture(autouse=True)
def cleanup_test_session(session: Session):
    yield
    session.rollback()
    session.close()


class TestAcademySeederExecution:
    def test_seeder_execution_and_row_counts(self, session: Session):
        """Verify seeder runs and produces expected row counts."""
        seed_academy(session=session)

        # 1. 6 Modules matching the 6 IDH Roadmap steps
        modules = (
            session.query(AcademyModule)
            .order_by(AcademyModule.order_index)
            .all()
        )
        assert len(modules) == 6
        assert [m.order_index for m in modules] == [1, 2, 3, 4, 5, 6]

        # 2. 20 Chapters, one per designed chapter page
        chapters = (
            session.query(AcademyChapter)
            .order_by(AcademyChapter.id)
            .all()
        )
        assert len(chapters) == 20

        # Verify module chapter breakdown
        m1_chapters = [c for c in chapters if c.module_id == 1]
        m2_chapters = [c for c in chapters if c.module_id == 2]
        m3_chapters = [c for c in chapters if c.module_id == 3]
        m4_chapters = [c for c in chapters if c.module_id == 4]
        m5_chapters = [c for c in chapters if c.module_id == 5]
        m6_chapters = [c for c in chapters if c.module_id == 6]

        assert len(m1_chapters) == 4
        assert len(m2_chapters) == 2
        assert len(m3_chapters) == 5
        assert len(m4_chapters) == 1
        assert len(m5_chapters) == 5
        assert len(m6_chapters) == 3

        # Module titles and reading times follow the design's curriculum
        assert [m.title for m in modules] == [
            "The concept of Living Income",
            "Laying the Groundwork",
            "Measuring & Analysis",
            "Building the Business Case",
            "Implementing Solutions",
            "Reporting & Sharing Insights",
        ]
        for module in modules:
            assert module.estimated_minutes == sum(
                c.estimated_minutes for c in chapters
                if c.module_id == module.id
            )

        # 3. 10 Catalog Tags
        tags = session.query(AcademyTag).order_by(AcademyTag.id).all()
        assert len(tags) == 10
        expected_slugs = [
            "income-measurement",
            "income-gap",
            "benchmark",
            "due-diligence",
            "gender",
            "procurement",
            "responsible-pricing",
            "diversification",
            "farmer-segmentation",
            "climate-resilience",
        ]
        assert [t.slug for t in tags] == expected_slugs

        # 4. 32 Tag Relations (13 modules + 19 chapters)
        relations = session.query(AcademyTagRelation).all()
        assert len(relations) == 32

        module_relations = [r for r in relations if r.module_id is not None]
        chapter_relations = [r for r in relations if r.chapter_id is not None]
        assert len(module_relations) == 13
        assert len(chapter_relations) == 19

        # 5. 48 Technical Resources
        resources = session.query(AcademyResource).all()
        assert len(resources) == 48
        resource_types = {r.resource_type for r in resources}
        assert AcademyResourceType.Guidance in resource_types
        assert AcademyResourceType.Tool in resource_types
        assert AcademyResourceType.Organisation in resource_types
        assert AcademyResourceType.Benchmark in resource_types
        assert AcademyResourceType.Research in resource_types
        assert AcademyResourceType.Platform in resource_types
        # Verify author is populated on all master resources
        assert all(r.author is not None and len(r.author.strip()) > 0 for r in resources)

        # 6. 13 Glossary Terms
        terms = session.query(AcademyGlossaryTerm).all()
        assert len(terms) == 13
        term_types = {t.term_type for t in terms}
        assert AcademyGlossaryTermType.Core in term_types
        assert AcademyGlossaryTermType.Finance in term_types
        assert AcademyGlossaryTermType.Additional in term_types

    def test_seeder_idempotency(self, session: Session):
        """Running the seeder multiple times must produce identical state."""
        # First run
        seed_academy(session=session)
        assert session.query(AcademyModule).count() == 6
        assert session.query(AcademyChapter).count() == 20
        assert session.query(AcademyTag).count() == 10
        assert session.query(AcademyTagRelation).count() == 32
        assert session.query(AcademyResource).count() == 48
        assert session.query(AcademyGlossaryTerm).count() == 13

        # Second run (idempotency check)
        seed_academy(session=session)
        assert session.query(AcademyModule).count() == 6
        assert session.query(AcademyChapter).count() == 20
        assert session.query(AcademyTag).count() == 10
        assert session.query(AcademyTagRelation).count() == 32
        assert session.query(AcademyResource).count() == 48
        assert session.query(AcademyGlossaryTerm).count() == 13


class TestAcademySeederConstraintsAndIntegrity:
    def test_foreign_key_and_xor_integrity(self, session: Session):
        """Verify FK references and XOR check constraint compliance."""
        seed_academy(session=session)

        # Chapter FK integrity
        chapters = session.query(AcademyChapter).all()
        for ch in chapters:
            assert ch.module is not None
            assert ch.module.id == ch.module_id
            assert ch.chapter_number >= 1

        # Tag relation XOR and FK integrity
        relations = session.query(AcademyTagRelation).all()
        for rel in relations:
            assert rel.tag is not None
            is_module_target = (
                rel.module_id is not None and rel.chapter_id is None
            )
            is_chapter_target = (
                rel.module_id is None and rel.chapter_id is not None
            )
            # Enforce strict XOR
            assert is_module_target ^ is_chapter_target

            if is_module_target:
                assert rel.module is not None
                assert rel.module.id == rel.module_id
            if is_chapter_target:
                assert rel.chapter is not None
                assert rel.chapter.id == rel.chapter_id

    def test_semantic_html_lesson_content(self, session: Session):
        """Verify lesson content adheres to semantic HTML requirements."""
        seed_academy(session=session)

        chapters = session.query(AcademyChapter).all()
        for ch in chapters:
            assert ch.content_html is not None
            assert ch.estimated_minutes > 0
            # Chapter title and intro; the designed screens ship with the
            # frontend
            assert "<h2>" in ch.content_html
            assert "</h2>" in ch.content_html
            assert "<p>" in ch.content_html
            assert "</p>" in ch.content_html

    def test_registered_user_non_interference(self, session: Session):
        """Verify seeder does not delete existing registered users."""
        # Ensure test user exists
        test_email = "academy_learner_seeder_test@akvo.org"
        existing_user = (
            session.query(User).filter(User.email == test_email).first()
        )
        if not existing_user:
            org = session.query(Organisation).first()
            org_id = org.id if org else 1
            existing_user = User(
                organisation=org_id,
                fullname="Academy Learner",
                email=test_email,
                password="hashed_test_password",
                role=UserRole.user,
            )
            session.add(existing_user)
            session.commit()
            session.refresh(existing_user)

        # Seed academy
        seed_academy(session=session)

        # Re-query user to confirm non-interference
        user_after_seed = (
            session.query(User).filter(User.id == existing_user.id).first()
        )
        assert user_after_seed is not None
        assert user_after_seed.email == test_email

        # Create progress record for this user
        first_chapter = (
            session.query(AcademyChapter)
            .order_by(AcademyChapter.id)
            .first()
        )
        progress = AcademyUserChapterProgress(
            user_id=existing_user.id,
            chapter_id=first_chapter.id,
            status=AcademyChapterProgressStatus.completed,
        )
        session.add(progress)
        session.commit()
        assert session.query(AcademyUserChapterProgress).count() >= 1

        # Running seeder resets curriculum and user progress cleanly
        # while keeping the user account intact
        seed_academy(session=session)
        assert (
            session.query(User).filter(User.id == existing_user.id).first()
            is not None
        )
        assert session.query(AcademyUserChapterProgress).count() == 0

        # Cleanup test user
        session.delete(existing_user)
        session.commit()


class TestAcademySeederFallbackAndStandalone:
    def test_smart_fallback_constants_integrity(self):
        """Verify fallback dataset lengths and structures."""
        assert len(DEFAULT_TAGS) == 10
        assert len(DEFAULT_MODULES) == 6
        assert len(DEFAULT_CHAPTERS) == 20
        assert len(DEFAULT_TAG_RELATIONS) == 32
        assert len(DEFAULT_RESOURCES) == 9
        assert len(DEFAULT_GLOSSARY_TERMS) == 13

    def test_load_curriculum_from_csv(self, tmp_path):
        """Curriculum rows become modules, chapters and tag relations."""
        csv_file = tmp_path / "curriculum.csv"
        csv_file.write_text(
            CURRICULUM_HEADER
            + "1,Basics,About basics,blue,Gender; Benchmark,1,One,4,"
            "Gender,First intro\n"
            "1,,,,,2,Two,6,,Second intro\n"
            "2,Next,,green,,1,Three,5,Income gap,Third intro\n",
            encoding="utf-8",
        )

        modules, chapters, relations = load_curriculum(str(csv_file))

        assert [
            (m["id"], m["title"], m["estimated_minutes"], m["icon_theme"])
            for m in modules
        ] == [(1, "Basics", 10, "blue"), (2, "Next", 5, "green")]
        assert modules[1]["description"] is None
        assert [
            (c["id"], c["module_id"], c["chapter_number"], c["title"])
            for c in chapters
        ] == [(1, 1, 1, "One"), (2, 1, 2, "Two"), (3, 2, 1, "Three")]
        assert chapters[0]["content_html"] == "<h2>One</h2><p>First intro</p>"
        assert [
            (r["tag_id"], r["module_id"], r["chapter_id"]) for r in relations
        ] == [(5, 1, None), (3, 1, None), (5, None, 1), (2, None, 3)]

    @pytest.mark.parametrize(
        "rows, message",
        [
            ("1,Basics,,,Unknown,1,One,4,,Intro\n", 'Unknown tag "Unknown"'),
            ("1,,,,,1,One,4,,Intro\n", "module 1 needs a module_title"),
            (
                "1,Basics,,,,1,One,4,,Intro\n1,Other,,,,2,Two,4,,Intro\n",
                'module 1 has two module_title values',
            ),
            ("1,Basics,,,,1,One,,,Intro\n", "estimated_minutes"),
            ("0,Basics,,,,1,One,4,,Intro\n", "module_number must be 1 or more"),
            ("1,Basics,,,,0,One,4,,Intro\n", "chapter_number must be 1 or more"),
            ("1,Basics,,,,1,One,0,,Intro\n", "estimated_minutes must be 1 or"),
            ("1,Basics,,,,1, ,4,,Intro\n", "chapter_title is empty on CSV line 2"),
            (
                "1,Basics,,,,1,One,4,,Intro\n1,,,,,1,Two,4,,Intro\n",
                "module 1 chapter 1 is listed twice",
            ),
        ],
    )
    def test_load_curriculum_rejects_bad_rows(self, tmp_path, rows, message):
        csv_file = tmp_path / "curriculum.csv"
        csv_file.write_text(CURRICULUM_HEADER + rows, encoding="utf-8")

        with pytest.raises(ValueError, match=message):
            load_curriculum(str(csv_file))

    def test_load_curriculum_reads_excel_utf8_bom(self, tmp_path):
        """A CSV re-saved from Excel starts with a UTF-8 BOM."""
        csv_file = tmp_path / "curriculum.csv"
        csv_file.write_text(
            CURRICULUM_HEADER + "1,Basics,,,,1,One,4,,Intro\n",
            encoding="utf-8-sig",
        )

        modules, chapters, _ = load_curriculum(str(csv_file))

        assert modules[0]["title"] == "Basics"
        assert chapters[0]["title"] == "One"

    def test_load_csv_when_missing(self):
        """load_csv must return None when file does not exist."""
        result = load_csv("non_existent_academy_file.csv")
        assert result is None

    def test_load_csv_when_present(self, tmp_path, monkeypatch):
        """load_csv must return DataFrame when CSV exists."""
        csv_file = tmp_path / "academy_test.csv"
        csv_file.write_text("id,name\n1,Test\n")

        monkeypatch.setattr("seeder.academy.MASTER_DIR", str(tmp_path))
        df = load_csv("academy_test.csv")
        assert df is not None
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert df.iloc[0]["name"] == "Test"

    def test_sync_table_sequence_graceful(self, session: Session):
        """sync_table_sequence handles valid and invalid table names gracefully."""
        sync_table_sequence(session, "academy_module")
        # Non-existent table should not crash
        sync_table_sequence(session, "invalid_non_existent_tbl")

    def test_standalone_run(self, session: Session):
        """Verify standalone run() entry point works cleanly."""
        session.close()
        run()

    def test_resources_only_reseeding(self, session: Session):
        """Verify isolated reseeding truncates and reseeds only resources."""
        from seeder.academy import truncate_academy_resources, seed_resources
        seed_academy(session=session)
        assert session.query(AcademyResource).count() == 48

        # Reseed only resources
        truncate_academy_resources(session)
        assert session.query(AcademyResource).count() == 0
        # Other tables remain intact
        assert session.query(AcademyModule).count() == 6
        assert session.query(AcademyChapter).count() == 20

        seed_resources(session)
        assert session.query(AcademyResource).count() == 48
        assert session.query(AcademyModule).count() == 6
        assert session.query(AcademyChapter).count() == 20
