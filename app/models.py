"""
app/models.py - the 7 database tables, written as Python classes ("models").

WHY THIS FILE EXISTS
    PostgreSQL stores data in tables. Instead of writing SQL by hand
    ("CREATE TABLE stops (...)"), we describe each table as a Python class.
    SQLAlchemy (the ORM) turns:
        a class      -> a table
        an attribute -> a column
        an object    -> a row
    Flask-Migrate reads these classes and creates the real tables (Step 3).

HOW IT CONNECTS
    - Every model inherits from db.Model (db comes from app/extensions.py).
    - create_app() imports this file, so Flask-Migrate can see all 7 tables.
    - Services (Day 3 onwards) read and write rows with db.session, e.g.
          db.session.add(Stop(name_en="Farmgate", latitude=23.7575, longitude=90.3893))
    - The route-search graph (Day 4) is built from the route_stops table.

THE 7 TABLES AND HOW THEY LINK
    users ----< favorites >---- stops
    users ----< reports   >---- buses
    buses ----< route_stops >-- stops      (the bus network = the graph)
    search_logs >-------------- stops
    ("----<" = one-to-many: one user has many favorites, etc.)

WHAT IF WE DON'T USE IT
    We would write raw SQL strings everywhere (easy to make mistakes and open
    to SQL injection attacks) and could not use migrations to change tables.

WORDS USED BELOW
    Mapped[int]          the column's Python type (int, str, float, bool, datetime)
    Mapped[str | None]   the column may be empty (NULL)
    primary_key=True     the row's unique ID, numbered automatically 1, 2, 3...
    ForeignKey(...)      this column points to a row in another table
    index=True           makes searching by this column fast
    unique=True          no two rows may have the same value
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class User(db.Model):
    """A person with an account: a passenger or an admin.

    WHY: favorites, reports and all admin features need to know WHO is asking.
    CONNECTS TO: favorites and reports (one user has many of each);
    login (Day 3) checks password_hash and puts the user's id and role in the JWT.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # unique: one account per email. index: login looks users up by email.
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # NEVER the real password - only its bcrypt hash (Day 3). A hash cannot be turned back into the password.
    password_hash: Mapped[str] = mapped_column(String(255))
    # "passenger" or "admin". Admin-only endpoints check this (Day 3).
    role: Mapped[str] = mapped_column(String(20), default="passenger")
    # Set by PostgreSQL itself when the row is created. Stored in UTC (timezone=True).
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        """How the object prints in the terminal, e.g. <User 3 rahim@test.com>. Helps debugging."""
        return f"<User {self.id} {self.email}>"


class Stop(db.Model):
    """A bus stop with its position on the map.

    WHY: stops are the NODES of the route-search graph. Latitude and longitude
    give the map position and the distance between stops (Haversine/OSRM).
    CONNECTS TO: route_stops (which buses stop here), favorites, search_logs.
    Loaded from data/stops.csv by the seed command (Day 2).
    """

    __tablename__ = "stops"

    id: Mapped[int] = mapped_column(primary_key=True)
    # English name, e.g. "Farmgate". unique: the seed command finds stops by name.
    name_en: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    # Bangla name, e.g. "ফার্মগেট". Optional now; ready for Bangla support (future work).
    name_bn: Mapped[str | None] = mapped_column(String(100))
    latitude: Mapped[float] = mapped_column(Float)  # Dhaka: about 23.7-23.9
    longitude: Mapped[float] = mapped_column(Float)  # Dhaka: about 90.3-90.5
    area: Mapped[str | None] = mapped_column(String(100))  # neighbourhood, e.g. "Tejgaon"

    def __repr__(self) -> str:
        return f"<Stop {self.id} {self.name_en}>"


class Bus(db.Model):
    """A bus service (company + route), e.g. "Bikash Paribahan, Mirpur 12 - Motijheel".

    WHY: each bus becomes a chain of stops in the graph; passengers need its name.
    CONNECTS TO: route_stops (its stops, in order), reports (complaints about it).
    """

    __tablename__ = "buses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), index=True)  # company / operator name on the bus
    route_label: Mapped[str] = mapped_column(String(200))  # e.g. "Mirpur 10 - Motijheel"
    # "bus" now. "metro" is reserved so Metro Rail can join the same search later (future work).
    transport_type: Mapped[str] = mapped_column(String(20), default="bus")
    # True = it returns on the same road, so the search may use its stops in BOTH directions.
    is_bidirectional: Mapped[bool] = mapped_column(Boolean, default=True)
    # False = hidden from search (e.g. route suspended) without deleting it.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Python shortcut, not a column: bus.route_stops gives this bus's stops, sorted by sequence.
    # cascade "delete-orphan": deleting a bus also deletes its route_stops rows.
    route_stops: Mapped[list["RouteStop"]] = relationship(
        back_populates="bus", order_by="RouteStop.sequence", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Bus {self.id} {self.name}>"


class RouteStop(db.Model):
    """One stop on one bus's route, with its position in the order.

    WHY: a bus has many stops and a stop is served by many buses (many-to-many).
    This "link table" stores each pair PLUS the order (sequence) and the road
    distance to the next stop. THIS TABLE IS THE GRAPH the search walks (Day 4).

    Example rows for one bus:  sequence 1 Mirpur 10 (1.1 km to next)
                               sequence 2 Kazipara  (0.8 km to next) ...
                               last stop            (None - no next stop)
    """

    __tablename__ = "route_stops"
    # One bus cannot have two stops at the same position.
    __table_args__ = (UniqueConstraint("bus_id", "sequence", name="uq_bus_sequence"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # ondelete CASCADE: if the bus is deleted in the database, its rows here go too.
    bus_id: Mapped[int] = mapped_column(ForeignKey("buses.id", ondelete="CASCADE"), index=True)
    # ondelete RESTRICT: the database REFUSES to delete a stop that a bus still uses.
    stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id", ondelete="RESTRICT"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)  # 1, 2, 3 ... in travel order
    # Calculated ONCE when data is loaded (OSRM or Haversine) so searches stay fast.
    distance_to_next_km: Mapped[float | None] = mapped_column(Float)

    bus: Mapped["Bus"] = relationship(back_populates="route_stops")
    stop: Mapped["Stop"] = relationship()  # rs.stop.name_en gives the stop's name

    def __repr__(self) -> str:
        return f"<RouteStop bus={self.bus_id} seq={self.sequence} stop={self.stop_id}>"


class Favorite(db.Model):
    """A From -> To trip a passenger saved (FR-10).

    WHY: passengers repeat the same trips daily. We save the stop pair, not the
    result, so opening a favorite re-runs the search and always shows current routes.
    """

    __tablename__ = "favorites"
    # The same user cannot save the same trip twice.
    __table_args__ = (UniqueConstraint("user_id", "from_stop_id", "to_stop_id", name="uq_user_favorite"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Deleting a user deletes their favorites too.
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    from_stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id", ondelete="CASCADE"))
    to_stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
        
    # Python shortcuts (no new columns): favorite.from_stop.name_en, favorite.to_stop.name_en
    from_stop: Mapped["Stop"] = relationship(foreign_keys=[from_stop_id])
    to_stop: Mapped["Stop"] = relationship(foreign_keys=[to_stop_id])


class Report(db.Model):
    """A passenger's report about wrong information or overcharging (FR-11).

    WHY: route data and fares change; reports let passengers help keep data right.
    An admin reviews it and changes the status; the passenger gets an email (FR-14, Day 5).
    """

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Optional. SET NULL: if the bus is deleted, the report stays but loses the link.
    bus_id: Mapped[int | None] = mapped_column(ForeignKey("buses.id", ondelete="SET NULL"))
    type: Mapped[str] = mapped_column(String(20))  # "wrong_info" or "overcharging"
    message: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)  # open / reviewed / closed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship()  # report.user.email - who to email when the status changes

    bus: Mapped["Bus | None"] = relationship()  # report.bus.name - shown to the admin
    


class SearchLog(db.Model):
    """One row per search, for the admin dashboard (FR-12): "most searched trips".

    WHY a separate table: it grows fast and holds no personal data (no user_id),
    so it can be counted and cleaned up without touching anything else.
    """

    __tablename__ = "search_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    from_stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id", ondelete="CASCADE"))
    to_stop_id: Mapped[int] = mapped_column(ForeignKey("stops.id", ondelete="CASCADE"))
    # index: the dashboard filters by date ("last 7 days").
    searched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)