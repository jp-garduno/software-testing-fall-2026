import java.awt.Component;
import java.awt.Container;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;
import java.io.File;
import java.nio.file.Path;
import java.util.concurrent.atomic.AtomicReference;
import javax.imageio.ImageIO;
import javax.swing.JScrollPane;
import javax.swing.SwingUtilities;
import javax.swing.JTable;
import org.apache.jmeter.reporters.ResultCollector;
import org.apache.jmeter.save.CSVSaveService;
import org.apache.jmeter.util.JMeterUtils;
import org.apache.jmeter.visualizers.StatVisualizer;

class AggregateCapture {
    private static void layout(Component component) {
        if (component instanceof Container container) {
            container.doLayout();
            for (Component child : container.getComponents()) {
                layout(child);
            }
        }
    }

    private static JScrollPane findTablePane(Container parent) {
        for (Component child : parent.getComponents()) {
            if (child instanceof JScrollPane pane && pane.getViewport().getView() instanceof JTable) {
                return pane;
            }
            if (child instanceof Container container) {
                JScrollPane pane = findTablePane(container);
                if (pane != null) return pane;
            }
        }
        return null;
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            throw new IllegalArgumentException("Usage: AggregateCapture JMETER_HOME results.jtl output.png");
        }
        JMeterUtils.setJMeterHome(args[0]);
        JMeterUtils.loadJMeterProperties(Path.of(args[0], "bin", "jmeter.properties").toString());
        JMeterUtils.initLocale();

        AtomicReference<StatVisualizer> visualizer = new AtomicReference<>();
        SwingUtilities.invokeAndWait(() -> {
            StatVisualizer panel = new StatVisualizer();
            ResultCollector collector = (ResultCollector) panel.createTestElement();
            collector.setName("Aggregate Report");
            panel.configure(collector);
            panel.setFile(Path.of(args[1]).getFileName().toString());
            visualizer.set(panel);
        });

        StatVisualizer panel = visualizer.get();
        CSVSaveService.processSamples(args[1], panel, new ResultCollector());
        // StatVisualizer publishes new rows on its Swing refresh timer.
        Thread.sleep(750);
        BufferedImage image = new BufferedImage(1440, 310, BufferedImage.TYPE_INT_RGB);
        SwingUtilities.invokeAndWait(() -> {
            JScrollPane pane = findTablePane(panel);
            JTable table = (JTable) pane.getViewport().getView();
            if (table.getRowCount() < 2) throw new IllegalStateException("No sample rows loaded");
            table.setRowHeight(22);
            table.getColumnModel().getColumn(0).setPreferredWidth(220);
            pane.setColumnHeaderView(table.getTableHeader());
            panel.setSize(image.getWidth(), image.getHeight());
            layout(panel);
            Graphics2D graphics = image.createGraphics();
            panel.printAll(graphics);
            graphics.dispose();
        });
        ImageIO.write(image, "png", new File(args[2]));
        System.exit(0);
    }
}
