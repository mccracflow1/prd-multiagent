import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update as sql_update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from .base import CRUDBase
from ..models.domain import PRD, EstadoPRD, EstadoFeedback, prd_historia


class PRDService(CRUDBase[PRD]):

    async def create(self, db: AsyncSession, *, obj_in: dict) -> PRD:  # type: ignore[override]
        """Crea un PRD usando INSERT directo con RETURNING.

        Sobreescribe CRUDBase.create() porque el patrón db.add() + flush()
        activa el cascade "delete-orphan" en Feature.prds, lo que provoca un
        lazy-load de feature.prds en contexto async → MissingGreenlet.
        Usando pg_insert().returning() se emite SQL puro sin tocar el ORM.
        """
        if "id" not in obj_in:
            obj_in = {**obj_in, "id": uuid.uuid4()}

        stmt = (
            insert(PRD)
            .values(**obj_in)
            .on_conflict_do_nothing(index_elements=["id"])
            .returning(PRD.id)
        )
        result = await db.execute(stmt)
        prd_id = result.scalar_one()
        prd = await self.get(db, prd_id)
        return prd  # type: ignore[return-value]

    async def listar_por_feature(
        self, db: AsyncSession, *, feature_id: uuid.UUID
    ) -> list[PRD]:
        result = await db.execute(
            select(PRD)
            .where(PRD.feature_id == feature_id)
            .order_by(PRD.creado_en)
        )
        return list(result.scalars().all())

    async def actualizar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        obj_in: dict,
    ) -> PRD | None:
        """UPDATE directo sobre columnas escalares — incrementa version."""
        obj_in_clean = {k: v for k, v in obj_in.items() if v is not None}
        if not obj_in_clean:
            return await self.get(db, id)

        result = await db.execute(
            sql_update(PRD)
            .where(PRD.id == id)
            .values(**obj_in_clean, version=PRD.version + 1)
            .returning(PRD.id)
        )
        if result.scalar_one_or_none() is None:
            return None
        return await self.get(db, id)

    async def aprobar(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        aprobado_por: uuid.UUID,
    ) -> PRD | None:
        result = await db.execute(
            sql_update(PRD)
            .where(PRD.id == id)
            .values(
                estado=EstadoPRD.APROBADO,
                aprobado_por=aprobado_por,
                aprobado_en=datetime.now(timezone.utc),
                version=PRD.version + 1,
            )
            .returning(PRD.id)
        )
        if result.scalar_one_or_none() is None:
            return None
        return await self.get(db, id)

    async def registrar_feedback(
        self,
        db: AsyncSession,
        *,
        id: uuid.UUID,
        tipo: EstadoFeedback,
        comentarios: str,
    ) -> PRD | None:
        result = await db.execute(
            sql_update(PRD)
            .where(PRD.id == id)
            .values(
                feedback_revision={"tipo": tipo.value, "comentarios": comentarios},
                estado_feedback=tipo,
                version=PRD.version + 1,
            )
            .returning(PRD.id)
        )
        if result.scalar_one_or_none() is None:
            return None
        return await self.get(db, id)

    async def asociar_historias(
        self,
        db: AsyncSession,
        *,
        prd_id: uuid.UUID,
        hu_ids: list[uuid.UUID],
    ) -> None:
        """Asocia HUs al PRD en la tabla prd_historia (INSERT directo).

        No hace refresh() del ORM para no disparar lazy-load de prd.historias.
        El llamador debe releer el PRD con self.get() si necesita el estado actualizado.
        """
        for hu_id in hu_ids:
            stmt = (
                insert(prd_historia)
                .values(prd_id=prd_id, historia_usuario_id=hu_id)
                .on_conflict_do_nothing()
            )
            await db.execute(stmt)
        await db.flush()


prd_service = PRDService(PRD)
