/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

class DiscountDashboard extends Component {

    setup() {
        this.rpc = rpc;
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            period: "daily",
            date_from: "",
            date_to: "",
            showRange: false,
            data: {},
        });
        this.charts = {};
        this.loadData();
    }

    async loadData() {
        this.state.data = await this.rpc("/discount_dashboard/data", {
            period: this.state.period,
            date_from: this.state.date_from,
            date_to: this.state.date_to,
        }) || {};
        setTimeout(() => this.renderAllCharts(), 100);
    }

    renderAllCharts() {
        this.renderChart('salesperson_chart', 'pie', this.state.data.discount_by_salesperson || {}, {
            backgroundColor: ['#007bff', '#28a745', '#ffc107', '#dc3545', '#17a2b8', '#6c757d'],
        });
        
        this.renderCustomerChart();
    }

    renderChart(canvasId, type, data = {}, options = {}) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        if (this.charts[canvasId]) this.charts[canvasId].destroy();
        
        const ctx = canvas.getContext('2d');
        const chartData = {
            labels: Object.keys(data),
            datasets: [{
                ...options,
                data: Object.values(data),
            }]
        };
        
        this.charts[canvasId] = new Chart(ctx, {
            type,
            data: chartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom', display: type === 'pie' } },
                scales: type === 'bar' ? { y: { beginAtZero: true } } : {}
            }
        });
    }

    renderCustomerChart() {
        const canvas = document.getElementById('customer_chart');
        if (!canvas) return;
        
        if (this.charts.customer_chart) this.charts.customer_chart.destroy();
        
        const trend = this.state.data.top_customers || {};
        this.charts.customer_chart = new Chart(canvas.getContext('2d'), {
            type: 'bar',
            data: {
                labels: Object.keys(trend),
                datasets: [{
                    label: "Discount",
                    data: Object.values(trend),
                    backgroundColor: "#6f42c1"
            }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom' } },
                scales: { y: { beginAtZero: true } }
            }
        });
    }

    async setPeriod(period) {
        Object.assign(this.state, { period, date_from: "", date_to: "", showRange: false });
        await this.loadData();
    }

    onDailyClick() { this.setPeriod("daily"); }
    onWeeklyClick() { this.setPeriod("weekly"); }
    onMonthlyClick() { this.setPeriod("monthly"); }
    onRangeClick() { this.state.showRange = true; }
    onCloseRange() { this.state.showRange = false; }

    async onApplyRange() {
        const { date_from, date_to } = this.state;
        if (!date_from || !date_to) return this.notify("Please select both dates", "warning");
        if (date_to < date_from) return this.notify("To Date cannot be earlier than From Date", "danger");
        
        this.state.period = "range";
        this.state.showRange = false;
        await this.loadData();
    }

    onPrintPDF() {
        window.open(`/discount_dashboard/download_pdf?period=${this.state.period}&date_from=${this.state.date_from}&date_to=${this.state.date_to}`, '_blank');
    }

    notify(message, type = "warning") {
        this.notification.add(message, { type });
    }

    openSaleOrders(name, domain) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name,
            res_model: "sale.order",
            views: [[false, "list"], [false, "form"]],
            domain,
            target: "current",
        });
    }

    openKPI(key, name) {
        const data = this.state.data?.[key];
        if (!data?.count) return this.notify(`No ${name} found`);
        this.openSaleOrders(name, [["id", "in", data.ids]]);
    }

    openDiscountProvided() { this.openKPI("discount_provided", "Discount Provided"); }
    openDiscountProvidedOrders() { this.openKPI("discount_provided_orders", "Total Discount Provided Orders"); }
    openApprovalInProcessOrders() { this.openKPI("approval_in_process_orders", "Sales Orders in Approval Process"); }
    openApprovalInProcessDiscount() { this.openKPI("approval_in_process_discount", "Pending Discount Amount"); }
}

DiscountDashboard.template = "discount_dashboard_template";

registry.category("actions").add("discount_dashboard", DiscountDashboard);
