"""The Prices leaderboard and its visible-only lookup of local checkpoints."""
from datetime import datetime, timezone

from PySide6.QtCore import (
    QEasingCurve, QItemSelectionModel, QPoint, QRect, QRectF,
    QSize, Qt, QVariantAnimation, Signal,
)
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QHBoxLayout, QListWidgetItem, QPushButton,
    QSizePolicy, QStackedLayout, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from .background_job import LatestJob
from .gui_currency import paint_icon
from .market_archive import DAY, utc_day
from .market_movers import MIN_MESO_CHANGE, MIN_SALES, PERIODS, read_movers
from .motion import enabled as motion_enabled
from .slide_surface import invalidate_surface
from .thumbnails import ThumbnailReveals, art_icon, placeholder_icon
from .smooth_scroll import SmoothListWidget
from .ui_components import text_label
from .widget_lifetime import retire_widget


MOVE_ROLE = Qt.ItemDataRole.UserRole
ROW_HEIGHT = 40


def when(stamp, pattern='%b %d %H:%M'):
    return datetime.fromtimestamp(stamp, timezone.utc).strftime(pattern)


class _ResultsFade(QWidget):
    """Paint only the departing image above the live replacement."""

    def __init__(self, pixels, parent):
        super().__init__(parent)
        self.pixels = pixels
        self.progress = 0.0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setStyleSheet('background:transparent; border:none;')
        self.setGeometry(parent.rect())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setOpacity(1.0 - self.progress)
        painter.drawPixmap(0, -round(self.progress * 5), self.pixels)


class MoversDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(1, ROW_HEIGHT)

    def paint(self, painter, option, index):
        move = index.data(MOVE_ROLE)
        painter.save()
        row = option.rect.adjusted(4, 1, -4, -1)
        active = option.state & (QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_MouseOver)
        if active:
            painter.fillRect(row, QColor('#303d51'))
        painter.setPen(QColor('#2b3748'))
        painter.drawLine(row.bottomLeft(), row.bottomRight())

        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if not icon:
            icon = placeholder_icon(30, painter.device().devicePixelRatioF())
        icon.paint(painter, QRect(row.x() + 7, row.center().y() - 15, 30, 30))

        small_font = QFont(option.font)
        small_font.setPixelSize(11)
        title_font = QFont(option.font)
        title_font.setPixelSize(13)
        title_font.setBold(True)
        align = Qt.AlignmentFlag.AlignVCenter
        align_right = Qt.AlignmentFlag.AlignRight | align
        left, end = row.x() + 43, row.right() - 7
        top = row.y() + 2

        current = f'{move.price:,}'
        previous = f'{move.previous_price:,} →'
        painter.setFont(title_font)
        title_metrics = painter.fontMetrics()
        current_width = title_metrics.horizontalAdvance(current)
        current_box = QRect(end - 19 - current_width, top, current_width, 17)
        painter.setPen(QColor('#e8eefa'))
        painter.drawText(current_box, align_right, current)
        paint_icon(painter, QRectF(end - 15, top + 1, 16, 15))

        painter.setFont(small_font)
        small = painter.fontMetrics()
        previous_width = small.horizontalAdvance(previous)
        previous_box = QRect(current_box.x() - previous_width - 5, top, previous_width, 17)
        painter.setPen(QColor('#b4c1d3'))
        painter.drawText(previous_box, align_right, previous)

        name = QRect(left, top, max(0, previous_box.x() - left - 10), 17)
        painter.setFont(title_font)
        painter.setPen(QColor('#e8eefa'))
        painter.drawText(name, align, title_metrics.elidedText(move.item.name, Qt.TextElideMode.ElideRight, name.width()))

        percent = f'{move.percent:+,.1f}%'
        delta = f'{move.change:+,}'
        bottom = top + 17
        percent_width = small.horizontalAdvance(percent)
        delta_width = small.horizontalAdvance(delta)
        percent_box = QRect(end - percent_width + 1, bottom, percent_width, 17)
        delta_box = QRect(percent_box.x() - delta_width - 24, bottom, delta_width, 17)
        painter.setFont(small_font)
        painter.setPen(QColor('#80cda7' if move.change > 0 else '#f09689'))
        painter.drawText(percent_box, align_right, percent)
        painter.drawText(delta_box, align_right, delta)
        paint_icon(painter, QRectF(delta_box.right() + 4, bottom + 2, 14, 13))

        count_box = QRect(left, bottom, max(0, delta_box.x() - left - 8), 17)
        counts = f'{move.previous_sales:,} → {move.sales:,}'
        unit = ' · per set' if move.item.per_set else ''
        reports = f'{counts} reports{unit}'
        if small.horizontalAdvance(reports) > count_box.width():
            reports = counts + unit
        report_width = small.horizontalAdvance(reports)
        if report_width > count_box.width():
            small_font.setStretch(max(65, count_box.width() * 100 // report_width))
            painter.setFont(small_font)
            small = painter.fontMetrics()
        painter.setPen(QColor('#98a9be'))
        painter.drawText(count_box, align, small.elidedText(reports, Qt.TextElideMode.ElideRight, count_box.width()))
        painter.restore()


class TopMovers(QWidget):
    chosen = Signal(object)
    images_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active = self.loading = self.failed = False
        self.catalog = self.report = None
        self.source_key = self.loaded_key = None
        self.thumbnails = None
        self.rows = ()
        self.replacing_rows = False
        self.job = LatestJob('lupin-movers', self)
        self.job.completed.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        filters = QHBoxLayout()
        filters.setSpacing(6)
        self.period = self.add_filter({PERIODS[0]: 'Daily', PERIODS[1]: 'Weekly'}, filters)
        filters.addStretch()
        self.direction = self.add_filter({0: 'Gainers', 1: 'Decliners'}, filters)
        layout.addLayout(filters)
        self.status = text_label('', 'color:#9eacbf;font-size:11px')
        self.status.setToolTip('Ranks changes in the reported 24-hour median price by percentage.\n'
                               f'Each snapshot needs {MIN_SALES} reports and the price must move by '
                               f'at least {MIN_MESO_CHANGE:,} mesos.')
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.status.setFixedHeight(18)
        layout.addWidget(self.status)
        self.results = QWidget()
        self.results_layout = QStackedLayout(self.results)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.results, 1)
        self.outgoing = None
        self.transition = QVariantAnimation(self)
        self.transition.setDuration(130)
        self.transition.setStartValue(0.0)
        self.transition.setEndValue(1.0)
        self.transition.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.transition.valueChanged.connect(self.advance_results)
        self.transition.finished.connect(self.finish_results)
        self.list = SmoothListWidget()
        self.artwork = ThumbnailReveals(self.list)
        self.list.setAccessibleName('Top Movers ranking')
        self.list.setItemDelegate(MoversDelegate(self.list))
        self.list.setUniformItemSizes(True)
        self.list.setMouseTracking(True)
        self.list.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setStyleSheet('QListWidget {background:#1c2532;border:1px solid #344154;border-radius:8px;}')
        self.list.itemClicked.connect(self.open_row)
        self.list.itemActivated.connect(self.open_row)
        self.list.verticalScrollBar().valueChanged.connect(self.scroll_changed)
        self.results_layout.addWidget(self.list)
        self.empty = text_label('', 'color:#b9c7da;font-size:13px;padding:14px;'
                                    'background:#1c2532;border:1px solid #344154;border-radius:8px', True)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.results_layout.addWidget(self.empty)
        self.filters = (self.period.checkedId(), self.direction.checkedId())
        self.render()

    def add_filter(self, choices, layout):
        group = QButtonGroup(self)
        for value, label in choices.items():
            button = QPushButton(label)
            button.setCheckable(True)
            button.setChecked(not group.buttons())
            button.setStyleSheet(
                'QPushButton {padding:5px 10px;} '
                'QPushButton:checked {background:#403525;border-color:#a68859;color:#f0d7a4;}'
            )
            group.addButton(button, value)
            layout.addWidget(button)
        group.idClicked.connect(self.change_filter)
        return group

    def change_filter(self, _value):
        filters = (self.period.checkedId(), self.direction.checkedId())
        if filters == self.filters:
            return
        self.filters = filters
        self.render(filter_change=True)

    def advance_results(self, value):
        if self.outgoing is None:
            return
        if not motion_enabled(self.results) or self.outgoing.geometry() != self.results.rect():
            self.finish_results()
            return
        self.outgoing.progress = float(value)
        self.outgoing.update()
        invalidate_surface(self.results)

    def finish_results(self):
        self.transition.stop()
        canvas, self.outgoing = self.outgoing, None
        if canvas is not None:
            retire_widget(self.results, canvas)
            invalidate_surface(self.results)

    def verticalScrollBar(self):
        return self.list.verticalScrollBar()

    def scroll_changed(self, _value):
        if not self.replacing_rows:
            self.images_changed.emit()

    def set_thumbnails(self, thumbnails):
        self.thumbnails = thumbnails
        thumbnails.ready.connect(self.on_thumbnail)

    def set_source(self, store, catalog):
        source = (store, getattr(store, 'archive_published', None), catalog)
        if source == self.source_key:
            return
        self.catalog = catalog
        self.source_key = source
        self.request()

    def set_active(self, active):
        if self.active == active:
            return
        self.active = active
        if active:
            self.request()
            if self.rows:
                self.images_changed.emit()
        else:
            self.job.cancel()
            self.loading = False
            self.finish_results()
            self.images_changed.emit()

    def request(self):
        if not self.active or self.source_key is None:
            return
        store, published, catalog = self.source_key
        if not (store and published and catalog) or self.loaded_key == self.source_key:
            if self.loading:
                self.job.cancel()
            self.loading, self.failed = False, False
            self.render()
            return
        self.loading, self.failed = True, False
        self.job.submit(lambda token: read_movers(store.cache, published, catalog, token.check))
        self.render()

    def accept(self, result):
        if not self.active:
            return
        self.loading = False
        self.failed = result.error is not None
        if not self.failed:
            self.report = result.value
            self.loaded_key = self.source_key
        self.render()

    def render(self, *, filter_change=False):
        period = self.period.checkedId()
        label = self.period.checkedButton().text()
        report = self.report
        published = self.source_key[1] if self.source_key else None
        window = report.windows[period] if report else None
        entries = ()
        status = empty = ''
        if report is not None and window.baseline_at is not None:
            status = f'{when(window.baseline_at)} → {when(report.published_at)} UTC · {window.compared:,} compared'
            gaining = self.direction.checkedId() == 0
            entries = window.gainers if gaining else window.decliners
            if not window.compared:
                empty = f'No items have {MIN_SALES} reported sales in both snapshots.'
            elif not entries:
                direction = 'gainers' if gaining else 'decliners'
                empty = f'No {direction} moved by at least {MIN_MESO_CHANGE:,} mesos.'
        elif self.loading and (report is None or report.earliest_at is None):
            empty = 'Reading saved prices…'
        elif self.failed:
            empty = 'Saved price history is unavailable.'
        elif not published:
            empty = 'Waiting for the shared market archive.'
        elif not self.catalog:
            empty = 'Waiting for the item list.'
        else:
            if report and report.earliest_at is not None:
                status = f'First saved prices · {when(report.earliest_at)} UTC'
                required = (utc_day(report.published_at) - period // DAY) * DAY
                baseline = when(required, '%b %d')
                empty = f'{label} needs a saved price snapshot for {baseline} UTC.'
                if utc_day(report.earliest_at) > utc_day(required):
                    first = when(utc_day(report.earliest_at) * DAY + period, '%b %d')
                    empty += f'\nEarliest possible comparison is {first} UTC.'
            else:
                empty = f'The {label.lower()} ranking needs two saved dates.'
        if status and self.loading:
            status += ' · Updating…'
        elif status and (self.failed or self.source_key != self.loaded_key):
            status += ' · Saved results'
        if self.status.text() != status:
            self.status.setText(status)
        changed = self.rows != entries
        empty_changed = self.empty.text() != empty
        first = not self.rows and bool(entries)
        animate = (first or filter_change and (changed or empty_changed)) and motion_enabled(self.results)
        before = self.results.grab() if animate and not self.results.size().isEmpty() else None
        if filter_change or before is not None:
            self.finish_results()
        if changed:
            self.replace_rows(entries, preserve_position=not filter_change)
        if empty_changed:
            self.empty.setText(empty)
        self.results_layout.setCurrentWidget(self.list if entries else self.empty)
        if before is not None:
            self.outgoing = _ResultsFade(before, self.results)
            self.outgoing.show()
            self.outgoing.raise_()
            self.transition.start()
        if changed or filter_change:
            self.images_changed.emit()
        invalidate_surface(self)

    def replace_rows(self, entries, *, preserve_position):
        view, bar = self.list, self.verticalScrollBar()
        position = bar.value() if preserve_position else 0
        anchor = view.itemAt(QPoint(0, 0)) if preserve_position else None
        anchor_offset = view.visualItemRect(anchor).top() if anchor is not None else None
        current = view.currentItem() if preserve_position else None
        selected = current is not None and current.isSelected()
        items = {view.item(index).data(MOVE_ROLE).item.game_id: view.item(index) for index in range(view.count())}
        incoming = tuple(entry.item.game_id for entry in entries)
        structural = tuple(items) != incoming
        if not preserve_position:
            view.smooth_wheel.stop()
        self.replacing_rows = True
        try:
            for unused in items.keys() - set(incoming):
                view.takeItem(view.row(items[unused]))
            for index, move in enumerate(entries):
                identity = move.item.game_id
                row = items.get(identity)
                if row is None:
                    row = QListWidgetItem(move.item.name)
                if row.data(MOVE_ROLE) != move:
                    row.setText(move.item.name)
                    row.setData(MOVE_ROLE, move)
                    unit = ' per set' if move.item.per_set else ''
                    row.setData(Qt.ItemDataRole.AccessibleTextRole,
                                f'{move.item.name}. 24-hour median from {move.previous_price:,} to {move.price:,} mesos{unit}. '
                                f'Change {move.change:+,} mesos, {move.percent:+,.1f} percent. '
                                f'Sales reports from {move.previous_sales:,} to {move.sales:,}.')
                    row.setToolTip(f'{move.item.name}\n{move.previous_price:,} → {move.price:,} mesos{unit} (24-hour median)\n'
                                   f'{move.previous_sales:,} → {move.sales:,} reported sales')
                if identity not in items:
                    self.set_image(row, identity)
                previous = view.row(row)
                if previous != index:
                    if previous >= 0:
                        view.takeItem(previous)
                    view.insertItem(index, row)
            if current is not None and view.row(current) >= 0:
                mode = QItemSelectionModel.SelectionFlag.ClearAndSelect if selected else QItemSelectionModel.SelectionFlag.NoUpdate
                view.setCurrentItem(current, mode)
            elif view.currentItem() is not None:
                view.setCurrentRow(-1)
            if structural:
                view.smooth_wheel.stop()
                view.doItemsLayout()
            if structural and anchor is not None and view.row(anchor) >= 0:
                view.scrollToItem(anchor, QAbstractItemView.ScrollHint.PositionAtTop)
                position = bar.value() - anchor_offset
            bar.setValue(position)
        finally:
            self.replacing_rows = False
        self.rows = entries

    def open_row(self, row):
        move = row.data(MOVE_ROLE)
        if self.active and self.outgoing is None and self.catalog and self.catalog.by_id.get(move.item.game_id) == move.item:
            self.chosen.emit(move.item)

    def visible_items(self):
        if not self.active or self.list.isHidden():
            return ()
        area = self.list.viewport().rect().adjusted(0, -ROW_HEIGHT, 0, ROW_HEIGHT)
        return tuple(row.data(MOVE_ROLE).item for i in range(self.list.count())
                     if self.list.visualItemRect(row := self.list.item(i)).intersects(area))

    def set_image(self, row, identity, *, animate=False):
        if not self.thumbnails:
            return
        image = self.thumbnails.image(identity)
        if image.isNull():
            return
        scale = self.list.devicePixelRatioF()
        key = (image.cacheKey(), scale)
        if row.data(MOVE_ROLE + 1) == key:
            return
        row.setData(MOVE_ROLE + 1, key)
        icon = art_icon(image, 30, scale)
        index = self.list.indexFromItem(row)
        if animate:
            icon = self.artwork.icon(index, icon, placeholder_icon(30, scale))
        row.setIcon(icon)
        self.artwork.changed(index)

    def on_thumbnail(self, identity):
        for index in range(self.list.count()):
            row = self.list.item(index)
            if row.data(MOVE_ROLE).item.game_id == identity:
                self.set_image(row, identity, animate=self.active)
                break

    def close(self):
        self.finish_results()
        self.job.close()
        return super().close()

    def hideEvent(self, event):
        self.finish_results()
        super().hideEvent(event)
